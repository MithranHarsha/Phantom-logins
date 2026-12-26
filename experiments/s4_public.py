"""E11: the RBA dataset. Needs data/rba/rba.npz from rba_load.py."""
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta

from phantom_logins.methods import grouped, hs19
from phantom_logins.observed import Observed, Window
from phantom_logins.score.persistence import shared_variance
from phantom_logins.sim.behavioural import Behaviour, People
from phantom_logins.sim.nulls import break_persistence, shuffle_failures

BLOCK, BLOCKS = 28, 13
STARTS = [0, 3, 6, 9]  # first ranking block; ranks on 3 blocks, estimates on the next


def load():
    z = np.load(RESULTS.parent / "data" / "rba" / "rba.npz")
    return {k: z[k] for k in z.files}


def blocks(d, keep, users):
    """Successes and failures by [block, user]."""
    b = np.minimum(d["day"][keep] // BLOCK, BLOCKS)
    cell = b.astype(np.int64) * users + d["user"][keep]
    size = (BLOCKS + 1) * users
    ok = d["ok"][keep]
    L, F = (np.bincount(cell[x], minlength=size).reshape(-1, users)[:BLOCKS] for x in (ok, ~ok))
    return L, F


def lags(name, L, F, trim):
    """Average over all pairs of blocks with the same gap; interval from resampled users."""
    N = L + F
    if trim:
        total = F.sum(0)
        keep = total <= np.quantile(total[N.sum(0) > 0], 0.999)
        F, N = F[:, keep], N[:, keep]
    rng = np.random.default_rng(1)
    rows = []
    for lag in range(1, BLOCKS):
        top = bottom = 0.0
        for a in range(BLOCKS - lag):
            pa, pb = F[a].sum() / N[a].sum(), F[a + lag].sum() / N[a + lag].sum()
            top = top + (F[a] - pa * N[a]) * (F[a + lag] - pb * N[a + lag])
            bottom = bottom + N[a].astype(float) * N[a + lag]
        some = bottom > 0
        t, b = top[some], bottom[some]
        w = [rng.poisson(1.0, t.size) for _ in range(100)]
        low, high = np.percentile([(x @ t) / (x @ b) for x in w], [2.5, 97.5])
        rows.append({"data": name, "trimmed": trim, "gap_days": lag * BLOCK, "users": int(some.sum()),
                     "shared_variance": t.sum() / b.sum(), "low": low, "high": high})
    return rows


def simulated(seed):
    rng = np.random.default_rng(seed)
    p = People(100_000, Behaviour(), rng)
    p.period(30)
    got = [p.period(BLOCK) for _ in range(BLOCKS)]
    return [r for trim in (False, True) for r in lags("simulator B", np.stack([l.sum(0) for l, _ in got]), np.stack([f.sum(0) for _, f in got]), trim)]


def methods(name, d, keep, users, L, F):
    rows = []
    for s in STARTS:
        rank = Window(L[s:s + 3].sum(0), F[s:s + 3].sum(0))
        now = Window(L[s + 3], F[s + 3])
        o = Observed(rank, now)
        window = keep & (d["day"] // BLOCK == s + 3)
        views = []
        for device in (0, 1):
            x = window & (d["device"] == device)
            size = int(d["browser"].max()) + 1
            w = Window(*(np.bincount(d["browser"][x & y], minlength=size) for y in (d["ok"], ~d["ok"])))
            views.append(Observed(w, w))
        # Unresolved: no success for this user and address that day.
        i = np.flatnonzero(window)
        key = pd.util.hash_array(d["user"][i]) ^ (d["ip"][i] * np.uint64(3)) ^ pd.util.hash_array(d["day"][i])
        _, k = np.unique(key, return_inverse=True)
        won = np.bincount(k, d["ok"][i]) > 0
        unresolved = (~d["ok"][i] & ~won[k]).sum()
        total = i.size
        got = {
            "HS19, accounts": hs19.estimate(o).ratio,
            "HS19, accounts, failures shuffled": hs19.estimate(shuffle_failures(o, 1)).ratio,
            "HS19, accounts, users swapped": hs19.estimate(break_persistence(o, 1)).ratio,
            "HS19, browsers": grouped.devices_apart([grouped.each_category(v) for v in views], views),
            "unresolved, all": unresolved / (total - unresolved),
        }
        rows += [{"data": name, "estimation_block": s + 3, "requests": total, "active_users": int((now.successes + now.failures > 0).sum()),
                  "failure_rate": now.failures.sum() / total, "listed_ip_share": d["listed"][window].mean(),
                  "method": m, "reported": r} for m, r in got.items()]
    return rows


def main():
    d = load()
    users = int(d["user"].max()) + 1
    n = np.bincount(d["user"], minlength=users)
    top = int(n.argmax())
    known = d["user"] != top
    wins = np.bincount(d["user"][d["ok"]], minlength=users)
    w = wins[(wins > 0) & (np.arange(users) != top)]
    facts = {
        "rows": d["user"].size, "users": users, "catch_all_rows": int(n[top]), "catch_all_successes": int(wins[top]),
        "successes": int(d["ok"].sum()), "users_with_a_success": w.size, "successes_per_user_mean": w.mean(),
        "successes_per_user_median": np.median(w), "successes_per_user_sd": w.std(), "successes_per_user_max": int(w.max()),
        "listed_ip_rows": int(d["listed"].sum()), "known_users_failure_rate": 1 - d["ok"][known].mean(),
        "last_day": int(d["day"].max()),
    }
    sets = {"known users": known, "not listed": known & ~d["listed"], "Norway, not listed": known & ~d["listed"] & d["norway"]}
    life, shared = [], []
    for name, keep in sets.items():
        L, F = blocks(d, keep, users)
        facts[f"{name}: rows"], facts[f"{name}: failure rate"] = int(keep.sum()), 1 - d["ok"][keep].mean()
        shared += [r for trim in (False, True) for r in lags(name, L, F, trim)]
        life += methods(name, d, keep, users, L, F)
    return facts, shared, life


if __name__ == "__main__":
    with save_meta("s4_public", [0, 7]), ProcessPoolExecutor(5) as pool:
        real, sims = pool.submit(main), list(pool.map(simulated, range(8)))
        facts, shared, rows = real.result()
        sim = pd.DataFrame([{**r, "seed": s} for s, x in enumerate(sims) for r in x])
        sim = sim.groupby(["data", "trimmed", "gap_days"], sort=False).agg(users=("users", "mean"), shared_variance=("shared_variance", "mean"),
              low=("shared_variance", "min"), high=("shared_variance", "max")).reset_index()
        shared = pd.concat([pd.DataFrame(shared), sim])
        shared.to_csv(RESULTS / "s4_persistence.csv", index=False)
        rows = pd.DataFrame(rows)
        rows.to_csv(RESULTS / "s4_public_methods.csv", index=False)
        pd.Series(facts).to_csv(RESULTS / "s4_public_facts.csv", header=["value"])
    print(pd.Series(facts).map("{:,.4g}".format).to_string())
    print(shared.pivot_table(index="gap_days", columns=["trimmed", "data"], values="shared_variance", sort=False).round(5).to_string())
    print((rows.pivot_table(index=["data", "method"], columns="estimation_block", values="reported", sort=False) * 100).round(1).to_string())
    print(rows.drop_duplicates(["data", "estimation_block"])[["data", "estimation_block", "requests", "active_users", "failure_rate", "listed_ip_share"]].round(3).to_string())
