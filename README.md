# phantom-logins

Can published label-free methods measure how much login traffic is an attack, or do they mistake ordinary differences between users for one?

**Status:** Stage 3 of 5. Two simulators and all planned methods except Herley 2023, so these are early results, not conclusions. See [notes/findings.md](notes/findings.md).

Everything is simulated and runs offline. No login traffic is sent to any server.

## Run it

```bash
uv sync
uv run pytest
uv run python experiments/e1_recovery.py
```

Other experiments: `e2_variation.py`, `e3_scale.py` (about 70 seconds and several GB of memory), `e5_nulls.py`, `choices.py`. Each writes three kinds of file to `results/`: one row per simulated site, a summary, and a record of the command, seeds, commit and versions.

Stage 2 adds `s2_*.py`. The slowest, `s2_recovery.py`, takes about three and a half minutes. `calibrate_b.py` compares the second simulator with published figures.
Stage 3 adds `s3_*.py`. `s3_alarms.py` takes about two minutes, the rest under 30 seconds each.

## Layout

- `src/phantom_logins/sim/` simulated sites, where the truth is known
- `src/phantom_logins/methods/` the methods under test, which only ever see counts
- `src/phantom_logins/score/` theory and scoring
- `notes/` plan, method specifications, related work, findings
- `pilot/` the original pilot, unchanged
