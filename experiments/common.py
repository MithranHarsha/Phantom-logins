"""Run many simulated sites in parallel and record how each result was made."""

import json
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from phantom_logins.methods import hs19, oracle
from phantom_logins.sim.nulls import break_persistence, shuffle_failures
from phantom_logins.sim.simple import Config, simulate

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SEEDS = 20
USERS = {"realistic": 8.0, "identical": None}
NULLS = {"none": None, "shuffle_failures": shuffle_failures, "break_persistence": break_persistence}


def one_site(job):
    """job = (row labels, Config, Settings, null name, seed). One row per site."""
    labels, config, settings, null, seed = job
    site = simulate(config, seed)
    observed = site.observed
    if NULLS[null]:
        observed = NULLS[null](observed, seed + 1_000_000)
    e = hs19.estimate(observed, settings, seed + 2_000_000)
    truth = site.estimation_labels
    return {
        **labels,
        "seed": seed,
        "true_ratio": truth.attack_ratio,
        "reported_ratio": e.ratio,
        "oracle_ratio": oracle.estimate(observed, truth.failure_rate),
        "lowest_rate": e.c_hat / (1 + e.c_hat),
        "lowest_group": e.lowest_group,
        "groups_agree": e.groups_agree,
        "unranked_share": e.unranked_share,
    }


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def run(name, conditions, workers=8, seeds=SEEDS):
    """conditions: list of (row labels, Config, Settings, null name)."""
    dirty = bool(git("status", "--porcelain", "--", "src", "experiments", "uv.lock"))
    commit = git("rev-parse", "HEAD")
    start = time.time()
    jobs = [(*c, seed) for c in conditions for seed in range(seeds)]
    with ProcessPoolExecutor(workers) as pool:
        rows = pd.DataFrame(pool.map(one_site, jobs, chunksize=1))
    RESULTS.mkdir(exist_ok=True)
    rows.to_csv(RESULTS / f"{name}_sites.csv", index=False)

    keys = list(conditions[0][0])
    rows["error"] = rows.reported_ratio - rows.true_ratio
    summary = rows.groupby(keys, sort=False, dropna=False).agg(
        sites=("seed", "size"),
        answered=("reported_ratio", "count"),
        true=("true_ratio", "mean"),
        reported=("reported_ratio", "mean"),
        reported_sd=("reported_ratio", "std"),
        reported_min=("reported_ratio", "min"),
        reported_max=("reported_ratio", "max"),
        bias=("error", "mean"),
        rmse=("error", lambda x: np.sqrt(np.mean(x**2))),
        oracle=("oracle_ratio", "mean"),
        groups_agree=("groups_agree", lambda x: x.dropna().astype(float).mean()),
    ).reset_index()
    summary.to_csv(RESULTS / f"{name}_summary.csv", index=False)
    meta = {
        "command": f"uv run python experiments/{Path(sys.argv[0]).name}",
        "commit": commit,
        "uncommitted_code": dirty,
        "seeds": [0, seeds - 1],
        "seconds": round(time.time() - start, 1),
        "machine": platform.platform(),
        "python": platform.python_version(),
        **{p: version(p) for p in ("numpy", "scipy", "pandas")},
    }
    (RESULTS / f"{name}_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    with pd.option_context("display.width", 220, "display.max_columns", 30, "display.max_rows", 200):
        print(summary.round(4).to_string(index=False))
    print(meta["seconds"], "seconds; uncommitted code:", dirty)
    return rows, summary


__all__ = ["Config", "USERS", "hs19", "replace", "run"]
