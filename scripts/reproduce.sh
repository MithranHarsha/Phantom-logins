#!/bin/sh
# Rerun every simulated experiment and compare the numbers with the saved ones.
# About 25 minutes on an Apple M4 Pro, and several GB of memory.
# Also runs the public data scripts if data/rba/rba-dataset.zip is there.
set -eu
cd "$(dirname "$0")/.."
uv sync --quiet
uv run pytest -q

for name in calibrate_b calibrate_never_fail refit several_features e1_recovery e2_variation e3_scale e5_nulls choices \
    s2_recovery s2_groupings s2_scale s2_causes s2_persistence s2_temporary \
    s3_tune_pros s3_twins s3_alarms s3_requests s4_repair s4_quiet; do
    echo "running $name"
    uv run python "experiments/$name.py" > /dev/null
done
uv run python experiments/s4_repair.py --design > /dev/null
for name in s3_tune_pros s3_alarms s3_requests s4_repair s4_quiet; do
    echo "running $name on refitted users"
    uv run python "experiments/$name.py" --refit > /dev/null
done

if [ -f data/rba/rba-dataset.zip ]; then
    for name in rba_load s4_public s4_public_checks; do
        echo "running $name"
        uv run python "experiments/$name.py" > /dev/null
    done
else
    echo "skipping public data: data/rba/rba-dataset.zip not found"
fi

uv run python experiments/figure.py
uv run python scripts/compare_results.py
