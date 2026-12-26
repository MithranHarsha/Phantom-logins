"""E6: sites with the same counts and different truths. Can anything tell them apart?"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta
from scipy.stats import chi2_contingency, kstest

from phantom_logins.methods import hs19
from phantom_logins.sim import twins

USERS, FLOOR = 300_000, 0.02


def histogram(o):
    """Joint counts of all four numbers a site has per account, capped to keep cells full."""
    cols = [np.minimum(x, c) for x, c in (
        (o.ranking.failures, 4), (o.ranking.successes // 4, 6),
        (o.estimation.failures, 3), (o.estimation.successes // 3, 5))]
    return np.bincount(np.ravel_multi_index(cols, (5, 7, 4, 6)), minlength=840)


def differ(a, b):
    t = np.stack([histogram(a), histogram(b)])
    t = t[:, t.sum(0) >= 20]
    return chi2_contingency(t).pvalue


def one(seed):
    p = FLOOR + (1 - FLOOR) * np.random.default_rng([seed, 1]).beta(0.5, 7.5, USERS)
    # Each site draws its own users from the same population, so nothing is shared but the law.
    p2 = FLOOR + (1 - FLOOR) * np.random.default_rng([seed, 2]).beta(0.5, 7.5, USERS)
    p3 = FLOOR + (1 - FLOOR) * np.random.default_rng([seed, 3]).beta(0.5, 7.5, USERS)
    sites = {
        "no attack, users differ": twins.simulate(p, p, 2, (7, 7), seed),
        "some attack, users differ less": twins.simulate(p2, (p2 + FLOOR) / 2, 2, (7, 7), seed + 10**6),
        "more attack, users identical": twins.simulate(p3, np.full(USERS, FLOOR), 2, (7, 7), seed + 2 * 10**6),
    }
    # Positive control: a site whose users really do fail slightly more.
    control = twins.simulate(np.minimum(p2 * 1.05, 0.99), np.minimum(p2 * 1.05, 0.99), 2, (7, 7), seed + 3 * 10**6)
    base = sites["no attack, users differ"].observed
    rows = [{"site": k, "seed": seed, "true_ratio": s.estimation_labels.attack_ratio,
             "hs19_reported": hs19.estimate(s.observed, seed=seed).ratio,
             "p_value": np.nan if s.observed is base else differ(base, s.observed)}
            for k, s in sites.items()]
    return rows + [{"site": "control: 5% more failures, no attack", "seed": seed, "true_ratio": 0.0,
                    "hs19_reported": hs19.estimate(control.observed, seed=seed).ratio,
                    "p_value": differ(base, control.observed)}]


if __name__ == "__main__":
    with save_meta("s3_twins", 100), ProcessPoolExecutor(8) as pool:
        d = pd.DataFrame([r for x in pool.map(one, range(100)) for r in x])
        d.to_csv(RESULTS / "s3_twins_sites.csv", index=False)
        s = d.groupby("site", sort=False).agg(
            sites=("seed", "size"), true=("true_ratio", "mean"), reported=("hs19_reported", "mean"),
            sd=("hs19_reported", "std"),
            told_apart_at_5pct=("p_value", lambda x: (x.dropna() < 0.05).mean()),
            p_uniform=("p_value", lambda x: kstest(x.dropna(), "uniform").pvalue if x.notna().any() else np.nan))
        s.to_csv(RESULTS / "s3_twins_summary.csv")
    print(s.round(4).to_string())
