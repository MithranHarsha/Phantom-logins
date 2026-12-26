"""Could the persistence in the RBA dataset be an artefact? Two checks added after seeing it."""
import numpy as np
import pandas as pd
from common import RESULTS
from meta import save_meta
from s4_public import BLOCKS, blocks, load

import s4_public
from phantom_logins.methods import hs19
from phantom_logins.observed import Observed, Window
from phantom_logins.sim.nulls import break_persistence

GAPS = [0, 1, 2, 8, 29, 85, 400]
NAMES = ["same day", "1 day", "2 to 7 days", "8 to 28 days", "29 to 84 days", "85 days or more"]


def main():
    d = load()
    users = int(d["user"].max()) + 1
    n = np.bincount(d["user"], minlength=users)
    keep = (d["user"] != n.argmax()) & ~d["listed"] & d["norway"]
    fails = np.bincount(d["user"][keep & ~d["ok"]], minlength=users)
    active = np.bincount(d["user"][keep], minlength=users) > 0
    normal = fails <= np.quantile(fails[active], 0.999)

    # 1. Rows are in time order, so a stable sort by user keeps each user's order.
    i = np.flatnonzero(keep & normal[d["user"]])
    i = i[np.argsort(d["user"][i], kind="stable")]
    u, day, bad = d["user"][i], d["day"][i], ~d["ok"][i]
    assert (np.diff(day.astype(int))[u[1:] == u[:-1]] >= 0).all()
    shuffled = bad[np.lexsort((np.random.default_rng(0).random(u.size), u))]
    pair = u[1:] == u[:-1]
    gap = np.digitize((day[1:].astype(int) - day[:-1])[pair], GAPS) - 1
    rows = []
    for name, x in (("as published", bad), ("each user's outcomes shuffled", shuffled)):
        a, b = x[:-1][pair], x[1:][pair]
        for g, label in enumerate(NAMES):
            s = gap == g
            rows.append({"data": name, "gap": label, "pairs": int(s.sum()),
                         "fail_after_fail": b[s & a].mean(), "fail_after_success": b[s & ~a].mean()})
    timing = pd.DataFrame(rows)

    # 2. Only users seen to succeed in the first two blocks, measured afterwards.
    L, F = blocks(d, keep, users)
    chosen = L[:2].sum(0) > 0
    s4_public.BLOCKS = BLOCKS - 2
    shared = [r for t in (False, True) for r in s4_public.lags("succeeded in first 56 days", L[2:, chosen], F[2:, chosen], t)]
    reported = []
    for s in [2, 5, 8, 9]:
        o = Observed(Window(L[s:s + 3, chosen].sum(0), F[s:s + 3, chosen].sum(0)), Window(L[s + 3, chosen], F[s + 3, chosen]))
        now = o.estimation
        reported.append({"estimation_block": s + 3, "failure_rate": now.failures.sum() / (now.failures + now.successes).sum(),
                         "hs19_accounts": hs19.estimate(o).ratio, "users_swapped": hs19.estimate(break_persistence(o, 1)).ratio})
    facts = {"users_without_success": int(((n > 0) & (np.bincount(d["user"][d["ok"]], minlength=users) == 0)).sum()), "chosen_users": int(chosen.sum())}
    return timing, pd.DataFrame(shared), pd.DataFrame(reported), facts


if __name__ == "__main__":
    with save_meta("s4_public_checks", [0, 1]):
        timing, shared, reported, facts = main()
        timing.to_csv(RESULTS / "s4_timing_check.csv", index=False)
        shared.to_csv(RESULTS / "s4_persistence_chosen.csv", index=False)
        reported.to_csv(RESULTS / "s4_public_chosen_methods.csv", index=False)
    print(facts); print(timing.round(3).to_string()); print(shared.round(5).to_string()); print(reported.round(4).to_string())
