"""Record how a result was made."""
import json
import platform
import sys
import time
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path

from common import RESULTS, git


@contextmanager
def save_meta(name, seeds, **extra):
    dirty = bool(git("status", "--porcelain", "--", "src", "experiments", "uv.lock"))
    commit, start = git("rev-parse", "HEAD"), time.time()
    yield
    (RESULTS / f"{name}_meta.json").write_text(json.dumps({
        "command": f"uv run python experiments/{Path(sys.argv[0]).name}", "commit": commit,
        "uncommitted_code": dirty, "seeds": seeds, **extra, "seconds": round(time.time() - start, 1),
        "machine": platform.platform(), "python": platform.python_version(),
        **{p: version(p) for p in ("numpy", "scipy", "pandas")}}, indent=2) + "\n")
    print(f"== {name}: {time.time() - start:.0f}s, uncommitted code: {dirty}")
