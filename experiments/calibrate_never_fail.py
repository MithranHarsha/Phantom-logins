"""Tune simulator B so that 33% of users never fail, as published. Runs no detection method.

In trial runs, removing saved passwords was not enough on its own. People must also be more alike in typing or in how often they log in. There are several ways to get there, so
we fit three to the same six figures. "a bit of each" was chosen as the main version, because
it needs no extreme setting, before HS19 was run on any of them.
"""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from common import RESULTS

from phantom_logins.sim.behavioural import Behaviour, People

TARGETS = {  # Gossamer, university 1
    "requests per user per day": 0.278,
    "share of requests failing": 0.0501,
    "share of requests from mobile": 0.31,
    "mobile failure rate": 0.0402,
    "desktop failure rate": 0.0545,
    "users with no failures in 212 days": 0.3321,
}


def habits(saved, alike, activity_shape, saved_mobile=0.8):
    """saved and alike shrink the first version's saved passwords and personal differences."""
    return {"manager": 0.25 * saved, "saved_desktop": 0.15 * saved, "saved_mobile": saved_mobile,
            "stale_app": 0.015, "forget_per_day": 0.001,  # half the first version's
            "typo_spread": 0.8 * alike, "forget_spread": 0.8 * alike, "activity_shape": activity_shape}


ROUTES = {  # s from 0 to 1 is found by bisection; a larger s means fewer people who never fail
    "a bit of each": lambda s: habits(0.5, 1 - s, 2.0, saved_mobile=0.4),
    "more alike typing": lambda s: habits(0.0, 1 - s, 1.0),
    "more even use": lambda s: habits(0.0, 1.0, 1 / (1 - 0.95 * s)),
}


def measure(b, users, seed):
    p = People(users, b, np.random.default_rng(seed))
    p.period(30)
    L, F = p.period(212)
    f, n = F.sum(0), (L + F).sum(0)
    device = F.sum(1) / (L + F).sum(1)
    day = sum(p.period(1)).sum(0)
    return {
        "requests per user per day": n.mean() / 212,
        "share of requests failing": f.sum() / n.sum(),
        "share of requests from mobile": (L + F)[1].sum() / n.sum(),
        "mobile failure rate": device[1],
        "desktop failure rate": device[0],
        "users with no failures in 212 days": (f[L.sum(0) > 0] == 0).mean(),
        "mean requests per active user-day": day[day > 0].mean(),
    }


def fit(route):
    names = list(TARGETS)
    tuned = {"sessions_per_day": 0.27, "typo": 0.03, "mobile_typo_factor": 1.5, "mobile_share": 0.31}
    low, high = 0.0, 1.0
    for _ in range(9):  # bisect on s, matching the other figures again at each step
        s = (low + high) / 2
        for _ in range(4):
            got = measure(Behaviour(**ROUTES[route](s), **tuned), 60_000, 1)
            off = {k: TARGETS[k] / got[k] for k in names}
            tuned["sessions_per_day"] *= off["requests per user per day"]
            tuned["mobile_share"] *= off["share of requests from mobile"]
            tuned["typo"] = min(tuned["typo"] * off["desktop failure rate"] ** 1.5, 0.2)
            tuned["mobile_typo_factor"] *= (off["mobile failure rate"] / off["desktop failure rate"]) ** 1.5
        if got[names[-1]] > TARGETS[names[-1]]:
            low = s
        else:
            high = s
    settings = {k: round(float(v), 5) for k, v in {**ROUTES[route](s), **tuned}.items()}
    # Checked on a fresh, larger site.
    return route, settings, {k: float(v) for k, v in measure(Behaviour(**settings), 177_286, 0).items()}


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        fits = list(pool.map(fit, ROUTES))
    out = {}
    for route, settings, got in fits:
        print(f"\n{route}: {settings}")
        for k, v in got.items():
            print(f"  {k:38s} simulated {v:7.4f}  published {TARGETS.get(k, 1.99):7.4f}")
        out[route] = {"settings": settings, "simulated": got}
    out["published"] = {**TARGETS, "mean requests per active user-day": 1.99}
    (RESULTS / "calibration_never_fail.json").write_text(json.dumps(out, indent=2) + "\n")
