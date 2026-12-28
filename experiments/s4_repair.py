"""E10: can HS19 be repaired? `--design` uses the design seeds; the default uses fresh ones."""
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import pandas as pd
from common import RESULTS
from meta import save_meta
from people import MAIN, OTHERS, PREFIX

from phantom_logins.methods import hs19, repairs
from phantom_logins.observed import Observed, Window
from phantom_logins.sim.linked import LinkedConfig, LinkedSite

SITES = {
    "main": {},
    "devices not recognised, 20%": {"unlinked": 0.2},
    "devices not recognised, 50%": {"unlinked": 0.5},
    "people give up more": {"behaviour": replace(MAIN, quit_after_typo=0.2, reset=0.5)},
    "honest failures rise 20%": {"trouble_later": 1.2},
    **{k: {"behaviour": v} for k, v in OTHERS.items()},
}


def one(job):
    name, seed = job
    site = LinkedSite(LinkedConfig(**{"behaviour": MAIN, **SITES[name]}), seed)
    rows = []
    for start, since in (("under way", 0), ("new", 2)):
        for ratio in (0.0, 0.01, 0.05, 0.25):
            if ratio == 0 and since:
                continue
            (past, ranking, now), true = site.observe(ratio, since)
            plain = Observed(Window(ranking.successes, ranking.failures), Window(now.successes, now.failures))
            got = {
                "HS19, accounts": hs19.estimate(plain, seed=seed).ratio,
                "own past": repairs.against_past(past, now),
                "unresolved, all": repairs.unresolved(now),
                "unresolved, HS19": repairs.unresolved_hs19(ranking, now, seed=seed),
                "unresolved, own past": repairs.unresolved_against_past(past, now),
            }
            rows += [{"site": name, "attack": start if ratio else "none", "ratio": ratio, "seed": seed,
                      "method": m, "true": true, "reported": r} for m, r in got.items()]
    return rows


if __name__ == "__main__":
    design = "--design" in sys.argv
    seeds = range(7000, 7006) if design else range(9000, 9020)
    name = PREFIX + ("s4_repair_design" if design else "s4_repair")
    with save_meta(name, [seeds[0], seeds[-1]]), ProcessPoolExecutor(8) as pool:
        d = pd.DataFrame([r for x in pool.map(one, [(n, s) for n in SITES for s in seeds]) for r in x])
        d.to_csv(RESULTS / f"{name}_sites.csv", index=False)
        s = d.groupby(["site", "attack", "ratio", "method"], sort=False).agg(
            sites=("seed", "size"), answered=("reported", "count"), true=("true", "mean"),
            reported=("reported", "mean"), sd=("reported", "std")).reset_index()
        s.to_csv(RESULTS / f"{name}_summary.csv", index=False)
    print((s.pivot_table(index=["site", "method"], columns=["attack", "ratio"], values="reported", sort=False) * 100).round(2).to_string())
