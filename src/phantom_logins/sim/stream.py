"""Day-by-day traffic from simulator B, with attacks laid over the same quiet days.

Each user has their own IP address on each device. Real homes and offices share
addresses, so this flatters per-address rules.
"""

from dataclasses import dataclass, field

import numpy as np

from phantom_logins.observed import Day
from phantom_logins.sim.behavioural import Behaviour, People
from phantom_logins.sim.traffic import (
    BROWSERS,
    DESKTOP_BROWSERS,
    MOBILE_BROWSERS,
    _popularity,
)

REGIONS = 25
EVENT = 100


@dataclass(frozen=True)
class StreamConfig:
    users: int = 100_000
    behaviour: Behaviour = field(default_factory=Behaviour)
    warmup_days: int = 30
    days: int = 21
    wobble: float = 0.1  # sd of the log of each day's site-wide trouble
    site_spread: float = 0.0  # sd of the log of how much trouble this site has overall
    local_tastes: float = 0.0  # share of users whose browser choice depends on region


@dataclass(frozen=True)
class Attack:
    ratio: float
    addresses: int = 10_000
    browsers: int | None = 5  # None: same mix as real users
    regions: int | None = 12  # None: same mix as real users
    targeted_share: float = 0.8
    success: float = 0.001


class Stream:
    def __init__(self, config: StreamConfig, seed: int):
        self.seed, self.config = seed, config
        rng = np.random.default_rng(seed)
        n = config.users
        people = People(n, config.behaviour, rng)
        self.region = rng.choice(REGIONS, n, p=_popularity(REGIONS))
        desktop = rng.choice(DESKTOP_BROWSERS, n, p=_popularity(DESKTOP_BROWSERS))
        mobile = rng.choice(MOBILE_BROWSERS, n, p=_popularity(MOBILE_BROWSERS))
        local = rng.random(n) < config.local_tastes
        desktop = np.where(local, (desktop + self.region) % DESKTOP_BROWSERS, desktop)
        mobile = np.where(local, (mobile + self.region) % MOBILE_BROWSERS, mobile)
        self.browser = np.stack([desktop, DESKTOP_BROWSERS + mobile])
        level = np.exp(config.site_spread * np.random.default_rng([seed, 19]).standard_normal())
        people.typo, people.forget = np.minimum(people.typo * level, 0.5), people.forget * level
        people.period(config.warmup_days)
        self.quiet = []
        for _ in range(config.days):
            L, F = np.zeros((2, n), np.int64), np.zeros((2, n), np.int64)
            people.day(L, F, np.exp(config.wobble * rng.standard_normal()))
            device, user = np.nonzero(L + F)
            self.quiet.append((device, user, L[device, user], F[device, user]))
        self.daily_requests = np.mean([l.sum() + f.sum() for _, _, l, f in self.quiet])
        self.region_mix = np.bincount(self.region, minlength=REGIONS) / n
        self.browser_mix = np.bincount(
            np.concatenate([self.browser[d, u] for d, u, _, _ in self.quiet]), minlength=BROWSERS
        ).astype(float)
        self.browser_mix /= self.browser_mix.sum()

    def cells(self, day):
        """Legitimate successes and failures by [region, browser]."""
        d, u, l, f = self.quiet[day]
        cell = self.region[u] * BROWSERS + self.browser[d, u]
        size = REGIONS * BROWSERS
        return tuple(
            np.bincount(cell, x, size).astype(np.int64).reshape(REGIONS, BROWSERS) for x in (l, f)
        )

    def profile(self, attack: Attack):
        rng = np.random.default_rng([self.seed, 7])
        out = []
        for size, k, mix in ((REGIONS, attack.regions, self.region_mix), (BROWSERS, attack.browsers, self.browser_mix)):
            if k is None:
                out.append(mix)
            else:
                p = np.zeros(size)
                p[rng.choice(size, k, replace=False)] = 1 / k
                out.append(p)
        return np.outer(*out)

    def observe(self, day: int, attack: Attack | None = None):
        """Returns (Day, attack requests by [region, browser]). Only the first is for methods."""
        rng = np.random.default_rng([self.seed, 11, day])
        n = self.config.users
        d, u, l, f = self.quiet[day]
        L, F = self.cells(day)
        acc_l, acc_f = (np.bincount(u, x, n).astype(np.int64) for x in (l, f))
        address = f[f > 0]
        unresolved = int(f[l == 0].sum())
        # One block per user and device keeps each person's retries together.
        order = rng.permutation(l.size)
        blocks = np.stack([f[order], l[order]], 1).ravel()
        flags = np.repeat(np.tile([1, 0], l.size), blocks)
        attacks = np.zeros_like(L)
        if attack is not None and attack.ratio > 0:
            rng = np.random.default_rng([self.seed, 13, day])
            guesses = rng.poisson(attack.ratio * self.daily_requests)
            hits = rng.binomial(guesses, attack.success)
            misses = guesses - hits
            p = self.profile(attack).ravel()
            al, af = (rng.multinomial(x, p).reshape(L.shape) for x in (hits, misses))
            attacks = al + af
            unresolved += int(misses)
            L, F = L + al, F + af
            pool = np.flatnonzero(np.random.default_rng([self.seed, 17]).random(n) < attack.targeted_share)
            acc_l = acc_l + np.bincount(rng.choice(pool, hits), minlength=n)
            acc_f = acc_f + np.bincount(rng.choice(pool, misses), minlength=n)
            per = np.bincount(rng.integers(attack.addresses, size=misses))
            address = np.concatenate([address, per[per > 0]])
            flags = np.insert(
                flags, rng.integers(flags.size + 1, size=guesses),
                np.repeat([0, 1], [hits, misses]),
            )
        whole = flags.size // EVENT * EVENT
        events = flags[:whole].reshape(-1, EVENT).sum(1)
        return Day(events, address, L, F, acc_l, acc_f, unresolved), attacks
