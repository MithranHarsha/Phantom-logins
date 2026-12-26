"""The only thing an estimator may see: counts of successes and failures.

There is no label field here, and estimators reject any other type.
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Window:
    """Successful and failed logins per account over one period."""

    successes: np.ndarray
    failures: np.ndarray

    def __post_init__(self):
        if self.successes.shape != self.failures.shape:
            raise ValueError("successes and failures must have the same shape")


@dataclass(frozen=True)
class Observed:
    """Ranking and estimation periods never overlap (HS19 section IV-C)."""

    ranking: Window
    estimation: Window


def require_observed(data):
    if type(data) is not Observed:
        raise TypeError("estimators accept Observed only, so labels cannot reach them")
