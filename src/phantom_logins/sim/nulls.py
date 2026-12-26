"""Shuffles that remove lasting differences between users but keep site totals."""

import numpy as np

from phantom_logins.observed import Observed, Window


def _spread_failures(window, rng):
    requests = window.successes + window.failures
    failures = rng.multivariate_hypergeometric(
        requests, int(window.failures.sum()), method="marginals"
    )
    return Window(requests - failures, failures)


def shuffle_failures(observed: Observed, seed: int) -> Observed:
    """Deal each period's failures out at random across its requests."""
    rng = np.random.default_rng(seed)
    return Observed(
        _spread_failures(observed.ranking, rng), _spread_failures(observed.estimation, rng)
    )


def break_persistence(observed: Observed, seed: int) -> Observed:
    """Swap accounts in the estimation period only.

    Users still differ within each period, but ranking says nothing about the next one.
    """
    order = np.random.default_rng(seed).permutation(observed.estimation.successes.size)
    e = observed.estimation
    return Observed(observed.ranking, Window(e.successes[order], e.failures[order]))
