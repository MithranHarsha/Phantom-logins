"""Which requests are attacks? And how well does PROS measure the attack share?"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta
from people import MAIN, PREFIX

from phantom_logins.layout import DEVICE_COLUMNS
from phantom_logins.methods import grouped, hs19, pros, request_odds
from phantom_logins.observed import Observed, Window
from phantom_logins.score.ranking import summarise
from phantom_logins.sim.stream import Attack, Stream, StreamConfig

KINDS = {"spread out": {}, "few sources": {"browsers": 1, "regions": 1}, "look-alike": {"browsers": None, "regions": None}}
DAYS = 21
CUTOFFS = [0.005, 0.01, 0.02, 0.05]


def browsers(L, F):
    v = []
    for cols in DEVICE_COLUMNS:
        w = Window(L[:, cols].sum(0), F[:, cols].sum(0))
        v.append(Observed(w, w))
    s = hs19.Settings()
    return grouped.devices_apart([grouped.each_category(x, s) for x in v], v)


def one(job):
    """No past data here: each method works from the same 21 days it is judged on."""
    seed, tastes = job
    s = Stream(StreamConfig(days=DAYS, behaviour=MAIN, local_tastes=tastes), seed)
    share, rank = [], []
    for kind, kw in KINDS.items():
        for r in (0, 0.01, 0.05, 0.25):
            if r == 0 and kind != "spread out":
                continue
            seen = [s.observe(d, Attack(r, **kw) if r else None) for d in range(DAYS)]
            L, F = sum(x.successes for x, _ in seen), sum(x.failures for x, _ in seen)
            attack = sum(a for _, a in seen)
            req, legit = L + F, L + F - attack
            tag = {"local_tastes": tastes, "kind": kind if r else "none", "ratio": r, "seed": seed}
            true = attack.sum() / legit.sum()
            for c in CUTOFFS:
                share.append({**tag, "method": f"PROS, cutoff {c}", "true": true,
                              "reported": pros.attack_ratio_bound(req, pros.fit(req, c))})
            share.append({**tag, "method": "HS19, browsers", "true": true, "reported": browsers(L, F)})
            if r:
                for name, score in (("PROS", pros.odds(req, pros.fit(req))), ("HS19 odds", request_odds.odds(L, F))):
                    auc, caught = summarise(score, attack, legit)
                    rank.append({**tag, "method": name, "auc": auc, "caught_at_1pct": caught})
                # Reference: flag every failed login. Attack successes are 0.1% of attempts.
                legit_fail = sum(s.quiet[d][3].sum() for d in range(DAYS)) / legit.sum()
                attack_fail = (F.sum() - legit_fail * legit.sum()) / attack.sum()
                rank.append({**tag, "method": "failed login",
                             "auc": (1 + attack_fail - legit_fail) / 2,
                             "caught_at_1pct": min(0.01 / legit_fail, 1) * attack_fail})
    return share, rank


if __name__ == "__main__":
    jobs = [(s, t) for t in (0.0, 0.1, 0.3) for s in range(40)]
    with save_meta(f"{PREFIX}s3_requests", [0, 39]), ProcessPoolExecutor(8) as pool:
        got = list(pool.map(one, jobs))
        share = pd.DataFrame([r for a, _ in got for r in a])
        rank = pd.DataFrame([r for _, b in got for r in b])
        keys = ["local_tastes", "kind", "ratio", "method"]
        share.to_csv(RESULTS / f"{PREFIX}s3_share_sites.csv", index=False)
        rank.to_csv(RESULTS / f"{PREFIX}s3_ranking_sites.csv", index=False)
        a = share.groupby(keys, sort=False).agg(sites=("seed", "size"), answered=("reported", "count"),
            true=("true", "mean"), reported=("reported", "mean"), sd=("reported", "std")).reset_index()
        b = rank.groupby(keys, sort=False).agg(sites=("seed", "size"), auc=("auc", "mean"), auc_sd=("auc", "std"),
            caught=("caught_at_1pct", "mean"), caught_sd=("caught_at_1pct", "std")).reset_index()
        a.to_csv(RESULTS / f"{PREFIX}s3_share_summary.csv", index=False)
        b.to_csv(RESULTS / f"{PREFIX}s3_ranking_summary.csv", index=False)
    print((a.pivot_table(index=["local_tastes", "method"], columns=["kind", "ratio"], values="reported", sort=False) * 100).round(1).to_string())
    print(b.pivot_table(index=["local_tastes", "method"], columns=["kind", "ratio"], values=["auc", "caught"], sort=False).round(2).to_string())
