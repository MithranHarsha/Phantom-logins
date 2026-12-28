"""Herley 2023 with one and with several features, on simulator B refitted to 33%."""
import json
from concurrent.futures import ProcessPoolExecutor

import pandas as pd
from common import RESULTS
from meta import save_meta

from phantom_logins.methods import grouped, several
from phantom_logins.sim.behavioural import Behaviour, Config, simulate
from phantom_logins.sim.traffic import Attacker

FITS = json.loads((RESULTS / "calibration_never_fail.json").read_text())
PEOPLE = {k: Behaviour(**v["settings"]) for k, v in FITS.items() if k != "published"}
MAIN = "a bit of each"
CLEAN, COPIES = "leaves some clean", "copies real users"
ATTACKERS = {CLEAN: {}, COPIES: {"ip_share": 1.0, "browsers": None}}
SEEDS = 20


def one_site(job):
    labels, config, seed = job
    site = simulate(config, seed)
    v = site.views
    accounts = several.account_groups(v["account"], seed=seed)
    sets = {
        "browser": {"browser": v["browser"]},
        "ip range": {"ip range": v["ip"]},
        "browser + ip range": {"browser": v["browser"], "ip range": v["ip"]},
        "browser + ip range + account groups":
            {"browser": v["browser"], "ip range": v["ip"], "account groups": accounts},
    }
    rows = []
    for limit in (0.10, 0.25):
        for name, features in sets.items():
            e = several.estimate(features, v["account"], limit)
            rows.append({"features": name, "interval_limit": limit, "reported": e.ratio,
                         "taken_from": e.feature, "groups_used": e.groups_used})
    apart = grouped.all_groupings(v, seed=seed)["browser, devices apart"]
    rows.append({"features": "HS19, browsers, devices apart", "interval_limit": 0.10, "reported": apart,
                 "taken_from": "browser", "groups_used": None})
    return [{**labels, "seed": seed, "true": site.estimation_labels.attack_ratio, **r} for r in rows]


def conditions():
    def c(people, users=300_000, offices=False, how=CLEAN, ratio=0.0):
        labels = {"people": people, "users": users, "offices": offices, "attacker": how, "attack": ratio}
        return labels, Config(users=users, behaviour=PEOPLE[people], managed_offices=offices,
                              attacker=Attacker(ratio=ratio, **ATTACKERS[how]))
    return (
        [c(p) for p in PEOPLE] + [c(MAIN, offices=True)]
        + [c(MAIN, how=h, ratio=r) for h in ATTACKERS for r in (0.01, 0.05, 0.25)]
    ), [c(MAIN, users=1_000_000), c(MAIN, users=1_000_000, offices=True)]


if __name__ == "__main__":
    normal, large = conditions()
    with save_meta("several", [0, SEEDS - 1], large_site_seeds=[0, 9]):
        rows = []
        for group, seeds, workers in ((normal, SEEDS, 8), (large, 10, 4)):
            jobs = [(*c, s) for c in group for s in range(seeds)]
            with ProcessPoolExecutor(workers) as pool:
                rows += [r for site in pool.map(one_site, jobs) for r in site]
        d = pd.DataFrame(rows)
        d.to_csv(RESULTS / "several_sites.csv", index=False)
        keys = ["people", "users", "offices", "attacker", "attack", "features", "interval_limit"]
        s = d.groupby(keys, sort=False).agg(
            sites=("seed", "size"), answered=("reported", "count"), true=("true", "mean"),
            reported=("reported", "mean"), sd=("reported", "std"), low=("reported", "min"), high=("reported", "max"),
            groups_used=("groups_used", "mean"), taken_from=("taken_from", lambda x: x.mode()[0]),
        ).reset_index()
        s.to_csv(RESULTS / "several_summary.csv", index=False)
    s["case"] = s.people + ", " + s.users.astype(str) + s.offices.map({True: ", offices", False: ""}) + ", " + s.attacker
    for limit in (0.10, 0.25):
        t = s[s.interval_limit == limit].pivot_table(index=["case", "attack"], columns="features", values="reported", sort=False)
        print(f"\ninterval limit {limit:.0%}\n{(t * 100).round(2).to_string()}")
    print(s[(s.features.str.contains("ip")) & (s.interval_limit == 0.1)][["case", "attack", "features", "groups_used", "taken_from", "answered"]].to_string())
