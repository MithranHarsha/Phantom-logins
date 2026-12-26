"""PROS: Herley, USENIX Security 2022. Works on request counts by [region, browser].

Legitimate region and browser are taken to be independent within each device type.
"""

import numpy as np

from phantom_logins.layout import DEVICE_COLUMNS


CUTOFF = 0.01  # chosen on quiet sites by experiments/s3_tune_pros.py


def divergence(a, b):
    """Jensen-Shannon divergence between two rows of counts: a symmetric KL, 0 if proportional."""
    p, q = a / a.sum(), b / b.sum()
    m = (p + q) / 2

    def kl(x):
        some = x > 0
        return np.sum(x[some] * np.log(x[some] / m[some]))

    return (kl(p) + kl(q)) / 2


def clean_marginal(table, cutoff=CUTOFF, minimum=200):
    """Algorithm 1: pool the largest set of rows that share one distribution over columns."""
    rows = np.flatnonzero(table.sum(1) >= minimum)
    if rows.size < 2:
        return None
    best = None
    for s in rows:
        same = [r for r in rows if r == s or divergence(table[r], table[s]) <= cutoff]
        key = (len(same), table[same].sum())
        if best is None or key > best[0]:
            best = (key, same)
    if len(best[1]) < 2:
        return None
    pooled = table[best[1]].sum(0)
    return pooled / pooled.sum()


def fit(requests, cutoff=CUTOFF):
    """Clean distribution over [region, browser] for each device type, or None."""
    out = []
    for cols in DEVICE_COLUMNS:
        t = requests[:, cols]
        browser, region = clean_marginal(t, cutoff), clean_marginal(t.T, cutoff)
        out.append(None if browser is None or region is None else np.outer(region, browser))
    return out


def odds(requests, clean):
    """Algorithm 2, with the paper's placeholder 0.5. nan where there is no clean estimate."""
    out = np.full(requests.shape, np.nan)
    for cols, p0 in zip(DEVICE_COLUMNS, clean):
        t = requests[:, cols]
        if p0 is not None and t.sum():
            with np.errstate(divide="ignore", invalid="ignore"):
                out[:, cols] = np.where(t > 0, t / t.sum() / (0.5 * p0) - 1, np.nan)
    return out


def attack_ratio_bound(requests, clean):
    """Equation 12 caps the legitimate share, so this is a floor on attack / legitimate."""
    legit = total = 0.0
    for cols, p0 in zip(DEVICE_COLUMNS, clean):
        t = requests[:, cols]
        if p0 is None:
            return np.nan
        if t.sum():
            p = t / t.sum()
            legit += t.sum() * min(1.0, np.sum(p * p0) / np.sum(p0 * p0))
        total += t.sum()
    return total / legit - 1
