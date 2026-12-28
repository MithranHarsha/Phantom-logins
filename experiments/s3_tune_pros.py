"""Pick the PROS cutoff on quiet tuning sites only."""
import json
from concurrent.futures import ProcessPoolExecutor

from common import RESULTS
from people import MAIN, PREFIX

from phantom_logins.layout import DEVICE_COLUMNS
from phantom_logins.methods import pros
from phantom_logins.sim.stream import Stream, StreamConfig

CUTOFFS = [0.005, 0.01, 0.02, 0.05, 0.1]


def answers(seed):
    s = Stream(StreamConfig(days=14, behaviour=MAIN), seed)
    t = sum(d.successes + d.failures for d in (s.observe(i)[0] for i in range(14)))
    tables = [m for cols in DEVICE_COLUMNS for m in (t[:, cols], t[:, cols].T)]
    # The smallest cutoff at which some row is similar to every other row, in every table.
    need = max(
        min(max(pros.divergence(row, other) for other in m) for row in m) for m in tables
    )
    return [need <= x for x in CUTOFFS]


if __name__ == "__main__":
    with ProcessPoolExecutor(8) as pool:
        rows = list(pool.map(answers, range(1000, 1040)))
    share = {c: float(sum(r[i] for r in rows)) / len(rows) for i, c in enumerate(CUTOFFS)}
    chosen = next(c for c in CUTOFFS if share[c] >= 0.95)
    print(share, "chosen", chosen, "in code", pros.CUTOFF)
    (RESULTS / f"{PREFIX}s3_tune_pros.json").write_text(json.dumps({"share_seen_as_fully_clean": share, "chosen": chosen}, indent=2) + "\n")
