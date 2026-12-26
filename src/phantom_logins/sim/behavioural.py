"""Simulator B: failures come from what people do, day by day.

Nobody is given a failure rate. Users type passwords with some typos, let software
fill them in, forget them, retry, give up, reset, and leave old passwords saved on
devices. How much users differ, and for how long, follows from that.
"""

from dataclasses import dataclass, field

import numpy as np

from phantom_logins.observed import Observed
from phantom_logins.sim.simple import Labels, Site
from phantom_logins.sim.traffic import (
    DESKTOP,
    MOBILE,
    Attacker,
    assign_features,
    attack_profile,
    build_views,
)


@dataclass(frozen=True)
class Behaviour:
    sessions_per_day: float = 0.27
    activity_shape: float = 1.0  # gamma shape: lower means more uneven use
    mobile_share: float = 0.31
    manager: float = 0.25  # password manager on every device
    saved_desktop: float = 0.15  # others: password saved in the browser
    saved_mobile: float = 0.80
    typo: float = 0.03  # median chance of mistyping, per typed attempt
    typo_spread: float = 0.8  # sd of the log
    mobile_typo_factor: float = 1.5
    saved_failure: float = 0.003
    quit_after_typo: float = 0.05
    forget_per_day: float = 0.002  # median, for people who type
    forget_spread: float = 0.8
    guesses_when_forgotten: float = 3.0
    reset: float = 0.8  # chance of resetting rather than giving up
    settling_days: int = 14  # extra slips after a new password
    settling_failure: float = 0.10
    stale_device: float = 0.3  # saved copy is out of date after a reset
    stale_app: float = 0.03  # an app keeps retrying the old password
    stale_app_per_day: float = 4.0
    stale_app_days: float = 7.0

    @staticmethod
    def identical(**changes):
        """Everyone types, with the same skill and the same activity."""
        return Behaviour(**{
            "activity_shape": np.inf, "manager": 0.0, "saved_desktop": 0.0, "saved_mobile": 0.0,
            "typo_spread": 0.0, "forget_spread": 0.0, "mobile_typo_factor": 1.0, **changes,
        })


@dataclass(frozen=True)
class Config:
    users: int = 300_000
    behaviour: Behaviour = field(default_factory=Behaviour)
    ranking_days: int = 28
    gap_days: int = 0  # days between ranking and estimation
    estimation_days: int = 7
    warmup_days: int = 30
    attacker: Attacker = field(default_factory=Attacker)
    managed_offices: bool = False  # password-manager users share their own IP ranges


class People:
    def __init__(self, users, b, rng):
        self.b, self.rng, self.n = b, rng, users
        if np.isinf(b.activity_shape):
            self.activity = np.full(users, b.sessions_per_day)
        else:
            self.activity = rng.gamma(b.activity_shape, b.sessions_per_day / b.activity_shape, users)
        m = b.mobile_share
        self.mobile = rng.beta(1.5 * m, 1.5 * (1 - m), users)
        self.manager = rng.random(users) < b.manager
        self.saved = np.stack([
            self.manager | (rng.random(users) < b.saved_desktop),
            self.manager | (rng.random(users) < b.saved_mobile),
        ])
        self.typo = np.minimum(b.typo * np.exp(b.typo_spread * rng.standard_normal(users)), 0.5)
        self.forget = b.forget_per_day * np.exp(b.forget_spread * rng.standard_normal(users))
        self.forget[self.manager] = 0
        self.forgotten = np.zeros(users, bool)
        self.settling = np.zeros(users, np.int32)
        self.stale = np.zeros((2, users), bool)
        self.app_days = np.zeros(users, np.int32)

    def day(self, L, F, trouble=1.0):
        """Add one day of legitimate logins to L and F, both [device, user].

        trouble scales everyone's typos and forgetting for that day.
        """
        b, rng = self.b, self.rng
        self.forgotten |= rng.random(self.n) < self.forget * trouble
        for device, share in ((DESKTOP, 1 - self.mobile), (MOBILE, self.mobile)):
            sessions = rng.poisson(self.activity * share)
            who = np.flatnonzero(sessions)
            n = sessions[who]
            saved = self.saved[device, who]
            fails, wins = np.zeros(who.size, np.int64), np.zeros(who.size, np.int64)

            # An out-of-date saved password fails once per session until corrected.
            stale = self.stale[device, who]
            fails += np.where(stale, n, 0)
            self.stale[device, who] = stale & (rng.random(who.size) < 0.3)

            # A forgotten password: guess, then reset or give up. Uses up one session.
            lost = np.flatnonzero(self.forgotten[who] & ~saved)
            fails[lost] += np.minimum(rng.geometric(1 / b.guesses_when_forgotten, lost.size), 10)
            fixed = lost[rng.random(lost.size) < b.reset]
            wins[fixed] += 1
            n = n.copy()
            n[lost] -= 1
            ids = who[fixed]
            self.forgotten[ids] = False
            self.settling[ids] = b.settling_days
            for d in (DESKTOP, MOBILE):
                self.stale[d, ids] = self.saved[d, ids] & (rng.random(ids.size) < b.stale_device)
            broken = ids[rng.random(ids.size) < b.stale_app]
            self.app_days[broken] = rng.geometric(1 / b.stale_app_days, broken.size)

            # Ordinary sessions: each attempt succeeds, fails and quits, or fails and retries.
            slip = trouble * self.typo[who] * (b.mobile_typo_factor if device == MOBILE else 1)
            slip = slip + b.settling_failure * (self.settling[who] > 0)
            slip = np.where(saved, b.saved_failure, np.minimum(slip, 0.7))
            some = np.flatnonzero(n)
            e, k = slip[some], n[some]
            stop = 1 - e * (1 - b.quit_after_typo)
            retries = rng.negative_binomial(k, stop)
            quits = rng.binomial(k, e * b.quit_after_typo / stop)
            fails[some] += retries + quits
            wins[some] += k - quits
            L[device, who] += wins
            F[device, who] += fails

        app = np.flatnonzero(self.app_days)
        F[MOBILE, app] += rng.poisson(b.stale_app_per_day, app.size)
        self.app_days[app] -= 1
        self.settling = np.maximum(self.settling - 1, 0)

    def period(self, days):
        L, F = np.zeros((2, self.n), np.int64), np.zeros((2, self.n), np.int64)
        for _ in range(days):
            self.day(L, F)
        return L, F


def simulate(config: Config, seed: int) -> Site:
    rng = np.random.default_rng(seed)
    people = People(config.users, config.behaviour, rng)
    managed = people.manager if config.managed_offices else None
    features = assign_features(config.users, rng, managed)
    a = config.attacker
    profile = attack_profile(a, features, rng)
    targeted = rng.random(config.users) < a.targeted_share
    people.period(config.warmup_days)

    def observe(days):
        L, F = people.period(days)
        guesses = rng.poisson(targeted * (a.ratio * (L.sum() + F.sum()) / max(targeted.sum(), 1)))
        hits = rng.binomial(guesses, a.success)
        views = build_views(L, F, hits, guesses - hits, features, profile, rng)
        return views, Labels(L.sum(0), F.sum(0), hits, guesses - hits)

    ranking, ranking_labels = observe(config.ranking_days)
    people.period(config.gap_days)
    estimation, estimation_labels = observe(config.estimation_days)
    views = {k: Observed(ranking[k], estimation[k]) for k in ranking}
    return Site(views["account"], ranking_labels, estimation_labels, None, views)
