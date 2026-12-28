"""E9: how many guesses a day does each alarm miss?"""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy

import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta
from people import MAIN, PREFIX

from phantom_logins.methods.alarms import ALARMS
from phantom_logins.methods.repairs import REPAIR_ALARMS
from phantom_logins.sim.stream import Attack, Stream, StreamConfig

LEARN, WATCH = 14, 7
TUNING, TEST = range(1000, 1200), range(9000, 9060)
RATIOS = [0.001, 0.002, 0.005, 0.01, 0.015, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0]
KINDS = {"spread out": {}, "look-alike": {"browsers": None, "regions": None}, "already under way": {}}
METHODS = ALARMS | REPAIR_ALARMS


def learn(s, attack=None):
    history = [s.observe(d, attack)[0] for d in range(LEARN)]
    return {name: make().fit(history) for name, make in METHODS.items()}


def peak(s, learned, attack=None):
    """Highest score in the week. An alarm that declines every day scores -inf."""
    days = [s.observe(d, attack)[0] for d in range(LEARN, LEARN + WATCH)]
    out = {}
    for name, alarm in learned.items():
        alarm = deepcopy(alarm)
        x = np.array([alarm.score(d) for d in days])
        out[name] = np.where(np.isnan(x), -np.inf, x).max()
    return out


def one(seed):
    s = Stream(StreamConfig(days=LEARN + WATCH, behaviour=MAIN, site_spread=0.3), seed)
    clean = learn(s)
    runs = [("quiet", 0.0, peak(s, clean))]
    if seed in TEST:
        for kind, kw in KINDS.items():
            for r in RATIOS:
                a = Attack(r, **kw)
                runs.append((kind, r, peak(s, learn(s, a) if kind == "already under way" else clean, a)))
    return [{"seed": seed, "kind": k, "ratio": r, "requests": s.daily_requests, "method": m, "peak": x}
            for k, r, p in runs for m, x in p.items()]


if __name__ == "__main__":
    with save_meta(f"{PREFIX}s4_quiet", {"tuning": [1000, 1199], "test": [9000, 9059]}), ProcessPoolExecutor(6) as pool:
        d = pd.DataFrame([r for x in pool.map(one, [*TEST, *TUNING]) for r in x])
        tuning = d[d.seed.isin(TUNING)]
        limit = tuning.groupby("method").peak.quantile(0.95, interpolation="higher")
        test = d[d.seed.isin(TEST)].copy()
        test["caught"] = test.peak > test.method.map(limit)
        s = test.groupby(["kind", "method", "ratio"], sort=False).agg(
            sites=("seed", "size"), caught=("caught", "mean"), requests=("requests", "mean")).reset_index()
        s.to_csv(RESULTS / f"{PREFIX}s4_quiet_caught.csv", index=False)
        rows = []
        for (kind, m), g in s[s.kind != "quiet"].groupby(["kind", "method"], sort=False):
            missed = g[g.caught <= 0.5].ratio
            r = missed.max() if len(missed) else 0.0
            rows.append({"kind": kind, "method": m, "largest_missed_ratio": r,
                         "guesses_per_day": r * g.requests.mean(), "takeovers_per_week": r * g.requests.mean() * 7 * 0.001,
                         "never_caught_in_range": r == max(RATIOS)})
        q = pd.DataFrame(rows)
        q.to_csv(RESULTS / f"{PREFIX}s4_quiet_summary.csv", index=False)
    print("quiet weeks with an alarm:\n", (s[s.kind == "quiet"].set_index("method").caught * 100).round(0).to_string())
    print((q.pivot_table(index="method", columns="kind", values="largest_missed_ratio", sort=False) * 100).to_string())
    print("requests a day", round(s.requests.mean()))
    print((s[s.kind != "quiet"].pivot_table(index=["kind", "method"], columns="ratio", values="caught", sort=False) * 100).round(0).to_string())
