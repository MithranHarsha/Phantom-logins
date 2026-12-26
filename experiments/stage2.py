"""Shared runner for Stage 2: every grouping on every simulated site."""

import json
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from common import RESULTS, git

from phantom_logins.methods import grouped, hs19
from phantom_logins.sim import behavioural, simple
from phantom_logins.sim.nulls import break_persistence, shuffle_failures
from phantom_logins.sim.traffic import Attacker

NULLS = {"none": None, "shuffle_failures": shuffle_failures, "break_persistence": break_persistence}
B, Behaviour = behavioural.Config, behavioural.Behaviour


def A(attack_ratio=0.0, attacker=Attacker(), **kw):
    return simple.Config(attack_ratio=attack_ratio, attacker=attacker, **kw)


def one_site(job):
    labels, config, null, seed = job
    module = simple if isinstance(config, simple.Config) else behavioural
    site = module.simulate(config, seed)
    truth = site.estimation_labels.attack_ratio
    if NULLS[null]:
        got = {"account": hs19.estimate(NULLS[null](site.observed, seed + 10**6)).ratio}
    else:
        got = grouped.all_groupings(site.views, seed=seed)
    agree = hs19.estimate(site.observed, seed=seed).groups_agree
    return [
        {**labels, "grouping": g, "seed": seed, "true_ratio": truth, "reported_ratio": r,
         "legit_failure_rate": site.estimation_labels.failure_rate,
         "groups_agree": agree if g == "account" else None}
        for g, r in got.items()
    ]


def run(name, conditions, seeds=20, workers=8):
    """conditions: list of (row labels, Config, null name)."""
    dirty = bool(git("status", "--porcelain", "--", "src", "experiments", "uv.lock"))
    commit, start = git("rev-parse", "HEAD"), time.time()
    jobs = [(*c, s) for c in conditions for s in range(seeds)]
    with ProcessPoolExecutor(workers) as pool:
        rows = pd.DataFrame([r for site in pool.map(one_site, jobs, chunksize=1) for r in site])
    rows.to_csv(RESULTS / f"{name}_sites.csv", index=False)
    rows["error"] = rows.reported_ratio - rows.true_ratio
    summary = rows.groupby([*conditions[0][0], "grouping"], sort=False, dropna=False).agg(
        sites=("seed", "size"), answered=("reported_ratio", "count"), true=("true_ratio", "mean"),
        reported=("reported_ratio", "mean"), sd=("reported_ratio", "std"),
        low=("reported_ratio", "min"), high=("reported_ratio", "max"), bias=("error", "mean"),
        rmse=("error", lambda x: np.sqrt(np.mean(x**2))),
        legit_failure_rate=("legit_failure_rate", "mean"),
        groups_agree=("groups_agree", lambda x: x.dropna().astype(float).mean()),
    ).reset_index()
    summary.to_csv(RESULTS / f"{name}_summary.csv", index=False)
    meta = {
        "command": f"uv run python experiments/{Path(sys.argv[0]).name}", "commit": commit,
        "uncommitted_code": dirty, "seeds": [0, seeds - 1], "seconds": round(time.time() - start, 1),
        "machine": platform.platform(), "python": platform.python_version(),
        **{p: version(p) for p in ("numpy", "scipy", "pandas")},
    }
    (RESULTS / f"{name}_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"== {name}: {meta['seconds']}s, uncommitted code: {dirty}")
    return summary


def show(summary, rows, cols, where="grouping == 'account'", value="reported"):
    t = summary.query(where).pivot_table(index=rows, columns=cols, values=value, sort=False, dropna=False)
    print((t * 100).round(2).to_string(), "\n")
