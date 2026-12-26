"""Simulator A: each user has a fixed failure rate and every request is independent.

Counts per account are drawn directly for a whole period. Sums of independent
Poisson and binomial draws have the same distribution as request-by-request draws.
"""

from dataclasses import dataclass

import numpy as np

from phantom_logins.observed import Observed, Window
from phantom_logins.sim.traffic import Attacker, assign_features, attack_profile, build_views


@dataclass(frozen=True)
class Config:
    users: int = 300_000
    logins_per_day: float = 2.0
    mean_failure: float = 0.08
    concentration: float | None = 8.0  # Beta a+b; None makes all users identical
    ranking_days: int = 7
    estimation_days: int = 1
    attack_ratio: float = 0.0  # attack requests per legitimate request
    targeted_share: float = 0.8
    attack_success: float = 0.001
    persistence: float = 1.0  # share of users who keep their failure rate after ranking
    attacker: Attacker | None = None  # set to add IP and browser views; ratio etc. come from above

    def __post_init__(self):
        if self.users < 1 or self.ranking_days < 1 or self.estimation_days < 1:
            raise ValueError("users and days must be at least 1")
        if not 0 < self.mean_failure < 1 or not 0 <= self.attack_success <= 1:
            raise ValueError("rates must be probabilities")
        if self.attack_ratio < 0 or not 0 < self.targeted_share <= 1:
            raise ValueError("attack settings out of range")
        if self.concentration is not None and self.concentration <= 0:
            raise ValueError("concentration must be positive")
        if not 0 <= self.persistence <= 1:
            raise ValueError("persistence must be between 0 and 1")


@dataclass(frozen=True)
class Labels:
    """Who sent what. For scoring only."""

    legit_successes: np.ndarray
    legit_failures: np.ndarray
    attack_successes: np.ndarray
    attack_failures: np.ndarray

    @property
    def legit_requests(self):
        return int(self.legit_successes.sum() + self.legit_failures.sum())

    @property
    def attack_requests(self):
        return int(self.attack_successes.sum() + self.attack_failures.sum())

    @property
    def attack_ratio(self):
        return self.attack_requests / self.legit_requests

    @property
    def failure_rate(self):
        return int(self.legit_failures.sum()) / self.legit_requests


@dataclass(frozen=True)
class Site:
    observed: Observed
    ranking_labels: Labels
    estimation_labels: Labels
    user_failure_rate: np.ndarray | None = None
    views: dict[str, Observed] | None = None  # same traffic by account, IP range and browser


def simulate(config: Config, seed: int) -> Site:
    rng = np.random.default_rng(seed)
    n = config.users
    if config.concentration is None:
        rate = np.full(n, config.mean_failure)
    else:
        a = config.mean_failure * config.concentration
        rate = rng.beta(a, config.concentration - a, n)
    targeted = rng.random(n) < config.targeted_share

    def period(days, rate):
        requests = rng.poisson(config.logins_per_day * days, n)
        failures = rng.binomial(requests, rate)
        per_target = config.attack_ratio * config.logins_per_day * days / config.targeted_share
        guesses = rng.poisson(per_target * targeted)
        hits = rng.binomial(guesses, config.attack_success)
        labels = Labels(requests - failures, failures, hits, guesses - hits)
        window = Window(
            labels.legit_successes + labels.attack_successes,
            labels.legit_failures + labels.attack_failures,
        )
        return window, labels

    ranking, ranking_labels = period(config.ranking_days, rate)
    later = rate
    if config.persistence < 1 and config.concentration is not None:
        fresh = rng.beta(a, config.concentration - a, n)
        later = np.where(rng.random(n) < config.persistence, rate, fresh)
    estimation, estimation_labels = period(config.estimation_days, later)
    observed = Observed(ranking, estimation)
    views = None
    if config.attacker is not None:
        # A separate stream, so asking for views never changes the account counts.
        extra = np.random.default_rng([seed, 1])
        features = assign_features(n, extra)
        profile = attack_profile(config.attacker, features, extra)
        on_mobile = extra.random(n) < 0.31

        def split(t):
            L, F = (np.stack([x * ~on_mobile, x * on_mobile]) for x in (t.legit_successes, t.legit_failures))
            return build_views(L, F, t.attack_successes, t.attack_failures, features, profile, extra)

        before, after = split(ranking_labels), split(estimation_labels)
        views = {k: Observed(before[k], after[k]) for k in before}
    return Site(observed, ranking_labels, estimation_labels, rate, views)
