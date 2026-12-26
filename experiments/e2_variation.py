"""E2: how the invented attack grows as users differ more, against theory."""

import pandas as pd
from common import RESULTS, Config, hs19, run

from phantom_logins.score.phantom import phantom_ratio, predicted_lowest_rate

SPREADS = [None, 200, 50, 20, 12, 8, 5, 3, 2]

if __name__ == "__main__":
    _, s = run("e2_variation", [
        ({"concentration": c or float("inf"), "ranking_days": d},
         Config(concentration=c, ranking_days=d), hs19.Settings(), "none")
        for d in (1, 7, 28) for c in SPREADS
    ])
    p = 0.08
    s["predicted"] = [
        phantom_ratio(p, predicted_lowest_rate(p, c, 2 * d)) if c != float("inf") else 0.0
        for c, d in zip(s.concentration, s.ranking_days)
    ]
    out = s[["ranking_days", "concentration", "reported", "reported_sd", "predicted"]]
    out = out.assign(difference=out.reported - out.predicted)
    out.to_csv(RESULTS / "e2_theory.csv", index=False)
    print(out.round(4).to_string(index=False))
