"""E7 and E8: which alarms catch an attack, at the same false-alarm rate?

Thresholds come from quiet tuning sites. Attacks are scored on other sites.
"""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy

import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta
from people import MAIN, PREFIX

from phantom_logins.methods.alarms import ALARMS
from phantom_logins.sim.stream import Attack, Stream, StreamConfig

LEARN, WATCH = 14, 7
TUNING, TEST = range(1000, 1200), range(60)
RATIOS = [0.005, 0.01, 0.02, 0.05, 0.10, 0.25]
KINDS = {
    "spread out": {}, "few sources": {"addresses": 5, "browsers": 1, "regions": 1},
    "look-alike": {"browsers": None, "regions": None}, "already under way": {},
}
PUBLISHED = {"failures per address": {"10 a day": 9, "1,000 a day": 999}, "CUSUM, published step": {"H = 20": 20}}
Z = 1.96


def week(stream, learned, attack=None):
    out = {}
    days = [stream.observe(d, attack)[0] for d in range(LEARN, LEARN + WATCH)]
    for name, alarm in learned.items():
        alarm = deepcopy(alarm)
        out[name] = [alarm.score(d) for d in days]
    return out


def learn(stream, attack=None):
    history = [stream.observe(d, attack)[0] for d in range(LEARN)]
    return {name: make().fit(history) for name, make in ALARMS.items()}


def one(job):
    seed, wobble, spread = job
    s = Stream(StreamConfig(days=LEARN + WATCH, behaviour=MAIN, wobble=wobble, site_spread=spread), seed)
    quiet = learn(s)
    runs = [("quiet", 0.0, week(s, quiet))]
    if seed in TEST:
        for kind, kw in KINDS.items():
            for r in RATIOS:
                a = Attack(r, **kw)
                runs.append((kind, r, week(s, learn(s, a) if kind == "already under way" else quiet, a)))
    return [{"wobble": wobble, "spread": spread, "seed": seed, "kind": k, "ratio": r, "method": m,
             **{f"day{i + 1}": x for i, x in enumerate(v)}} for k, r, w in runs for m, v in w.items()]


def wilson(k, n):
    p = k / n
    mid, half = p + Z**2 / (2 * n), Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n * n))
    return (mid - half) / (1 + Z**2 / n), (mid + half) / (1 + Z**2 / n)


def evaluate(d, method, wobble, spread, threshold, label):
    cols = [f"day{i + 1}" for i in range(WATCH)]
    rows = []
    test = d[(d.method == method) & (d.wobble == wobble) & (d.spread == spread) & d.seed.isin(TEST)]
    for (kind, ratio), g in test.groupby(["kind", "ratio"], sort=False):
        fired = g[cols].fillna(-np.inf).to_numpy() > threshold
        hit = fired.any(1)
        low, high = wilson(hit.sum(), hit.size)
        rows.append({"wobble": wobble, "spread": spread, "method": method, "threshold_rule": label, "threshold": threshold,
                     "kind": kind, "ratio": ratio, "sites": hit.size, "detected": hit.mean(), "low": low,
                     "high": high, "median_days": np.median(fired.argmax(1)[hit] + 1) if hit.any() else np.nan})
    return rows


if __name__ == "__main__":
    conditions = [(0.1, 0.3), (0.1, 0.0), (0.0, 0.0), (0.2, 0.0)]
    if PREFIX:
        conditions = conditions[:1]  # the main comparison only
    jobs = [(s, w, x) for w, x in conditions for s in [*TUNING, *TEST]]
    with save_meta(f"{PREFIX}s3_alarms", {"tuning": [1000, 1199], "test": [0, 59]}), ProcessPoolExecutor(8) as pool:
        d = pd.DataFrame([r for x in pool.map(one, jobs, chunksize=2) for r in x])
        d.round(6).to_csv(RESULTS / f"{PREFIX}s3_alarms_sites.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
        rows = []
        for w, sp in conditions:
            for m in ALARMS:
                t = d[(d.method == m) & (d.wobble == w) & (d.spread == sp) & d.seed.isin(TUNING)]
                peak = t.filter(like="day").fillna(-np.inf).max(axis=1)
                rows += evaluate(d, m, w, sp, np.quantile(peak, 0.95, method="higher"), "matched")
                for label, x in PUBLISHED.get(m, {}).items():
                    rows += evaluate(d, m, w, sp, x, label)
        out = pd.DataFrame(rows)
        out.to_csv(RESULTS / f"{PREFIX}s3_alarms_summary.csv", index=False)
    m = out[out.threshold_rule == "matched"]
    for w, sp in conditions[:2]:
        x = m[(m.wobble == w) & (m.spread == sp)]
        print("wobble", w, "site spread", sp)
        print((x.pivot_table(index=["kind", "method"], columns="ratio", values="detected", sort=False) * 100).round(0).to_string())
    x = out[(out.threshold_rule != "matched") & (out.kind == "quiet")]
    print(x[["wobble", "spread", "method", "threshold_rule", "detected"]].to_string())
