"""HS19 with each way of grouping traffic. Inputs are Observed counts only."""

import numpy as np

from phantom_logins.methods import hs19
from phantom_logins.observed import Observed, require_observed


def each_category(data: Observed, settings=hs19.Settings()) -> hs19.Estimate:
    """Every category (e.g. browser version) is its own group; no ranking period needed.

    The paper takes the minimum directly for browsers. Ranking is only for accounts.
    """
    require_observed(data)
    L, F = data.estimation.successes.astype(float), data.estimation.failures.astype(float)
    total_L, total_F = L.sum(), F.sum()

    def declined():
        return hs19.Estimate(np.nan, np.nan, -1, None, 0.0, L, F)

    if total_L == 0:
        return declined()
    usable = np.flatnonzero(L > 0)
    width = hs19.half_width(F[usable], L[usable])
    # A category with no failures at all has a zero-width interval by equation 4, however
    # small it is. Require enough traffic to pin down the site's own rate as well.
    rate = total_F / (total_F + total_L)
    needed = 1.96 * np.sqrt(rate * (1 - rate) / (F[usable] + L[usable]))
    usable = usable[np.maximum(width, needed) <= settings.max_half_width * rate]
    if usable.size == 0:
        return declined()
    low = usable[np.argmin(F[usable] / L[usable])]
    c = F[low] / L[low]
    return hs19.Estimate(hs19.attack_ratio(total_F, total_L, c), c, int(low), None, 0.0, L, F)


def devices_apart(estimates, views) -> float:
    """Combine separate desktop and mobile estimates (HS19 section VI-B)."""
    legit = attack = 0.0
    for e, v in zip(estimates, views):
        L, F = v.estimation.successes.sum(), v.estimation.failures.sum()
        if np.isnan(e.c_hat):
            return np.nan
        legit += L * (1 + e.c_hat)
        attack += F - e.c_hat * L
    return float(attack / legit)


def all_groupings(views: dict[str, Observed], settings=hs19.Settings(), seed=0) -> dict[str, float]:
    for v in views.values():
        require_observed(v)
    devices = ("desktop", "mobile")
    accounts = [views[f"account_{d}"] for d in devices]
    browsers = [views[f"browser_{d}"] for d in devices]
    return {
        "account": hs19.estimate(views["account"], settings, seed).ratio,
        "account, devices apart": devices_apart(
            [hs19.estimate(v, settings, seed) for v in accounts], accounts
        ),
        "ip range": hs19.estimate(views["ip"], settings, seed).ratio,
        "browser": each_category(views["browser"], settings).ratio,
        "browser, devices apart": devices_apart([each_category(v, settings) for v in browsers], browsers),
    }
