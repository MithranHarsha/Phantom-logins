"""Pairs of sites that no method can tell apart from success and failure counts.

Take any site with no attack where user i makes Poisson requests at rate m and fails
with probability p_i. Choose any q_i <= p_i and define a second site where

    user i's own requests arrive at rate  m * (1 - p_i) / (1 - q_i)  and fail with q_i
    an attacker guesses user i's password at rate  m * (p_i - q_i) / (1 - q_i), never right

Successes per period are Poisson with mean m(1 - p_i) in both. Failures are Poisson with
mean m p_i in both, because m(1-p_i)q_i/(1-q_i) + m(p_i-q_i)/(1-q_i) = m p_i. Successes and
failures are independent, across periods and users, in both. So every count has exactly the
same distribution, while one site has no attack and the other does.
"""

import numpy as np

from phantom_logins.observed import Observed, Window
from phantom_logins.sim.simple import Labels, Site


def twin_rates(p, q, m=1.0):
    """(own request rate, attack rate) of the second site."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    if np.any(q > p) or np.any(q < 0) or np.any(p >= 1):
        raise ValueError("need 0 <= q <= p < 1")
    return m * (1 - p) / (1 - q), m * (p - q) / (1 - q)


def simulate(p, q, requests_per_day, days, seed) -> Site:
    """days = (ranking, estimation). q = p gives the site with no attack."""
    rng = np.random.default_rng(seed)
    own, attack = twin_rates(p, q, requests_per_day)

    def period(d):
        n = rng.poisson(own * d)
        failures = rng.binomial(n, q)
        guesses = rng.poisson(attack * d)
        labels = Labels(n - failures, failures, np.zeros_like(n), guesses)
        return Window(n - failures, failures + guesses), labels

    (ranking, a), (estimation, b) = period(days[0]), period(days[1])
    return Site(Observed(ranking, estimation), a, b, np.asarray(p))
