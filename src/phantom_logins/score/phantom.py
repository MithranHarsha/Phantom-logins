"""The attack HS19 should report when there is none."""

import numpy as np
from scipy.integrate import quad
from scipy.stats import beta


def phantom_ratio(p, p_min):
    """Follows from equation 7 with no attack."""
    return (p - p_min) / (1 - p)


def predicted_lowest_rate(mean, concentration, logins, groups=20):
    """True failure rate of the lowest group, from theory rather than simulation.

    Holds when more than one group's worth of accounts had no failures while ranking:
    the lowest group is then a random sample of them. Returns nan otherwise.
    """
    d = beta(mean * concentration, (1 - mean) * concentration)

    # Poisson(logins) requests, at least one, none failed.
    def clean(p):
        return np.exp(-logins * p) - np.exp(-logins)

    # Integrate over quantiles, which avoids the density's spike at zero.
    share = quad(lambda u: clean(d.ppf(u)), 0, 1, limit=200)[0]
    if share / (1 - np.exp(-logins)) < 1 / groups:
        return np.nan
    return quad(lambda u: d.ppf(u) * clean(d.ppf(u)), 0, 1, limit=200)[0] / share
