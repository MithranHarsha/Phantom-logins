"""Compare results/ with the committed versions. Exits with an error if any number moved."""
import gzip
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TOLERANCE = 1e-9  # relative, for harmless differences between machines


def committed(path):
    return subprocess.run(["git", "show", f"HEAD:{path}"], cwd=ROOT, capture_output=True, check=True).stdout


def table(raw, name):
    return pd.read_csv(io.BytesIO(gzip.decompress(raw) if name.endswith(".gz") else raw))


def main():
    names = subprocess.run(["git", "ls-files", "results"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    names = [n for n in names if not n.endswith("_meta.json")]  # these hold run times
    changed = []
    for n in names:
        old, new = committed(n), (ROOT / n).read_bytes()
        try:
            if n.endswith(".json"):
                same = json.loads(old) == json.loads(new)
            else:
                pd.testing.assert_frame_equal(table(old, n), table(new, n), rtol=TOLERANCE, atol=1e-12)
                same = True
        except AssertionError:
            same = False
        if not same:
            changed.append(n)
    print(f"{len(names) - len(changed)} of {len(names)} result files match")
    for n in changed:
        print("  different:", n)
    return bool(changed)


if __name__ == "__main__":
    sys.exit(main())
