"""Herley, TMLR 2023: the attack share from the best-looking group of any feature.

The signal is "login succeeded". Equation 5 takes the highest success rate over every group
of every feature as the legitimate rate, and equation 7 turns it into a bot share. We report
it as attack requests per legitimate request, so it can be compared with HS19.

The paper says confidence intervals should be considered but gives no rule. We use the same
one as for HS19: a group counts only if it has enough traffic to pin down its failure rate.
"""

from dataclasses import dataclass

import numpy as np

from phantom_logins.methods import hs19
from phantom_logins.observed import Observed, Window, require_observed


@dataclass(frozen=True)
class Estimate:
    ratio: float  # attack requests per legitimate request; nan if the method declines
    success_rate: float  # taken as the legitimate one
    feature: str  # which feature supplied it
    groups_used: int


def account_groups(data: Observed, settings=hs19.Settings(), seed=0) -> Observed:
    """HS19's account groups as one more feature. Our addition; not in the paper."""
    require_observed(data)
    parts = np.array_split(hs19.rank_accounts(data.ranking, settings, seed), settings.groups)
    w = data.estimation
    grouped = Window(*(np.array([x[p].sum() for p in parts]) for x in (w.successes, w.failures)))
    return Observed(grouped, grouped)


def estimate(features: dict[str, Observed], total: Observed, max_half_width=0.10) -> Estimate:
    """total: any view that covers all the site's traffic."""
    for v in (*features.values(), total):
        require_observed(v)
    L, F = total.estimation.successes.sum(), total.estimation.failures.sum()
    declined = Estimate(np.nan, np.nan, "", 0)
    if L == 0:
        return declined
    p = F / (F + L)
    best, where, used = -1.0, "", 0
    for name, v in features.items():
        l, f = v.estimation.successes.astype(float), v.estimation.failures.astype(float)
        keep = l > 0
        l, f = l[keep], f[keep]
        needed = 1.96 * np.sqrt(p * (1 - p) / (l + f))
        ok = np.maximum(hs19.half_width(f, l), needed) <= max_half_width * p
        used += int(ok.sum())
        if ok.any():
            top = (l[ok] / (l[ok] + f[ok])).max()
            if top > best:
                best, where = float(top), name
    if used == 0:
        return declined
    share = 1 - (L / (F + L)) / best  # equation 7
    return Estimate(float(share / (1 - share)), best, where, used)
