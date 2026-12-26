"""Compare simulator B with published figures. Does not run any detection method."""

import json

import numpy as np
from common import RESULTS

from phantom_logins.sim.behavioural import Behaviour, People

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    p = People(177_286, Behaviour(), rng)
    p.period(30)
    L, F = p.period(212)
    l, f = L.sum(0), F.sum(0)
    n = l + f
    seen = l > 0
    rate = (f / np.maximum(n, 1))[seen]
    device = F.sum(1) / (L + F).sum(1)
    day_l, day_f = p.period(1)
    per_day = (day_l + day_f).sum(0)
    rows = [  # name, simulated, published, how it was used
        ("requests per user per day", n.mean() / 212, 0.278, "fitted"),
        ("share of requests failing", f.sum() / n.sum(), 0.0501, "fitted"),
        ("share of requests from mobile", (L + F)[1].sum() / n.sum(), 0.31, "fitted"),
        ("mobile failure rate", device[1], 0.0402, "fitted"),
        ("desktop failure rate", device[0], 0.0545, "fitted"),
        ("users with no failures in 212 days", (f[seen] == 0).mean(), 0.3321, "held back"),
        ("mean requests per active user-day", per_day[per_day > 0].mean(), 1.99, "held back"),
        ("per-user failure rate: mean", rate.mean(), 0.08, "held back, other site"),
        ("per-user failure rate: best 10%", np.quantile(rate, 0.1), 0.004, "held back, other site"),
        ("per-user failure rate: worst 10%", np.quantile(rate, 0.9), 0.20, "held back, other site"),
    ]
    for name, sim, pub, use in rows:
        print(f"{name:40s} simulated {sim:7.4f}  published {pub:7.4f}  {use}")
    out = [dict(zip(("quantity", "simulated", "published", "use"), (a, float(b), c, d))) for a, b, c, d in rows]
    (RESULTS / "calibration_b.json").write_text(json.dumps(out, indent=2) + "\n")
