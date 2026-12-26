"""Simulator B with devices recognised, so we know which failures ended in a success.

Three periods: past, ranking, estimation. One quiet site, with attacks laid over it.
"""

from dataclasses import dataclass, field

import numpy as np

from phantom_logins.observed import LinkedWindow
from phantom_logins.sim.behavioural import Behaviour, People


@dataclass(frozen=True)
class LinkedConfig:
    users: int = 300_000
    behaviour: Behaviour = field(default_factory=Behaviour)
    warmup_days: int = 30
    days: tuple[int, int, int] = (28, 28, 7)
    unlinked: float = 0.0  # share of user-device-days where the device is not recognised
    trouble_later: float = 1.0  # honest typos and forgetting in the last period, as a multiple


class LinkedSite:
    def __init__(self, config: LinkedConfig, seed: int):
        self.seed, self.config = seed, config
        rng = np.random.default_rng(seed)
        n = config.users
        people = People(n, config.behaviour, rng)
        people.period(config.warmup_days)
        links = np.random.default_rng([seed, 23])
        self.quiet = []
        for i, days in enumerate(config.days):
            trouble = config.trouble_later if i == len(config.days) - 1 else 1.0
            total = np.zeros((3, n), np.int64)
            for _ in range(days):
                L, F = np.zeros((2, n), np.int64), np.zeros((2, n), np.int64)
                people.day(L, F, trouble)
                broken = (L == 0) | (links.random((2, n)) < config.unlinked)
                total += np.stack([L.sum(0), F.sum(0), (F * broken).sum(0)])
            self.quiet.append(total)

    def observe(self, ratio=0.0, since=0, targeted_share=0.8, success=0.001):
        """Attack from period `since` on. Returns (windows, true ratio in the last period).

        An attacker's failures are never followed by a success on the same device.
        """
        rng = np.random.default_rng([self.seed, 29])
        targeted = rng.random(self.config.users) < targeted_share
        windows, true = [], 0.0
        for i, (L, F, U) in enumerate(self.quiet):
            legit = L.sum() + F.sum()
            rate = ratio * legit / targeted.sum() if i >= since else 0.0
            guesses = rng.poisson(targeted * rate)
            hits = rng.binomial(guesses, success)
            misses = guesses - hits
            windows.append(LinkedWindow(L + hits, F + misses, U + misses))
            true = guesses.sum() / legit
        return windows, float(true)
