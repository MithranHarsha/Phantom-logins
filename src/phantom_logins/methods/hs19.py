"""Herley and Schechter, NDSS 2019, attack ratio using account groups.

Equation numbers refer to the paper. Open choices are listed in notes/method.md.
"""

from dataclasses import dataclass

import numpy as np

from phantom_logins.observed import Observed, require_observed


@dataclass(frozen=True)
class Settings:
    groups: int = 20
    no_success: str = "last"  # accounts with failures only: "last" or "drop"
    ties: str = "random"  # or "volume": busiest accounts first
    max_half_width: float = 0.10  # relative to the site's observed failure rate
    require_agreement: bool = False  # refuse to answer if the lowest groups disagree

    def __post_init__(self):
        if self.groups < 3:
            raise ValueError("need at least 3 groups")
        if self.no_success not in ("last", "drop"):
            raise ValueError("unknown no_success rule")
        if self.ties not in ("random", "volume"):
            raise ValueError("unknown ties rule")


@dataclass(frozen=True)
class Estimate:
    ratio: float  # attack requests per legitimate request; nan if the method declines
    c_hat: float
    lowest_group: int
    groups_agree: bool | None  # do the lowest and third-lowest intervals overlap?
    unranked_share: float
    group_successes: np.ndarray
    group_failures: np.ndarray


def attack_ratio(failures, successes, c):
    """Equation 7."""
    return (failures - c * successes) / (successes * (1 + c))


def half_width(failures, successes):
    """Equation 4."""
    n = failures + successes
    p = failures / n
    return 1.96 * np.sqrt(p * (1 - p) / n)


def rank_accounts(window, settings, seed):
    """Accounts in increasing order of F/L, leaving out those that cannot be ranked."""
    L, F = window.successes, window.failures
    keep = (L + F > 0) if settings.no_success != "drop" else (L > 0)
    who = np.flatnonzero(keep)
    L, F = L[who], F[who]
    # F/(F+L) increases with F/L, and equals 1 when L is 0, so one key covers both.
    key = F / (F + L)
    tie = np.random.default_rng(seed).random(who.size)
    if settings.ties == "volume":
        order = np.lexsort((tie, -(F + L), key))
    else:
        order = np.lexsort((tie, key))
    return who[order]


def estimate(data: Observed, settings: Settings = Settings(), seed: int = 0) -> Estimate:
    require_observed(data)
    ranked = rank_accounts(data.ranking, settings, seed)
    L, F = data.estimation.successes, data.estimation.failures
    parts = np.array_split(ranked, settings.groups)
    gL = np.array([L[p].sum() for p in parts], dtype=float)
    gF = np.array([F[p].sum() for p in parts], dtype=float)
    total_L, total_F = float(L.sum()), float(F.sum())
    unranked = 1 - ranked.size / L.size

    def declined(agree=None):
        return Estimate(np.nan, np.nan, -1, agree, unranked, gL, gF)

    usable = np.flatnonzero(gL > 0)
    if usable.size == 0 or total_L == 0:
        return declined()
    width = half_width(gF[usable], gL[usable])
    site_rate = total_F / (total_F + total_L)
    usable = usable[width <= settings.max_half_width * site_rate]
    if usable.size == 0:
        return declined()

    odds = gF[usable] / gL[usable]
    order = usable[np.argsort(odds, kind="stable")]
    low = order[0]
    agree = None
    if order.size >= 3:
        third = order[2]
        rate = gF / np.maximum(gF + gL, 1)
        w = half_width(gF[[low, third]], gL[[low, third]])
        agree = bool(rate[low] + w[0] >= rate[third] - w[1])
    if settings.require_agreement and not agree:
        return declined(agree)
    c_hat = gF[low] / gL[low]  # equation 8
    # c applies to any traffic, so use it on the whole site, including unranked accounts.
    ratio = attack_ratio(total_F, total_L, c_hat)
    return Estimate(ratio, c_hat, int(low), agree, unranked, gL, gF)
