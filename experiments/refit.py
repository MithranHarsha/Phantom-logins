"""The main results again, on simulator B refitted so that 33% of users never fail."""
import json

from common import RESULTS
from stage2 import Attacker, B, Behaviour, run, show

FITS = json.loads((RESULTS / "calibration_never_fail.json").read_text())
PEOPLE = {"first version": Behaviour()} | {
    k: Behaviour(**v["settings"]) for k, v in FITS.items() if k != "published"}

if __name__ == "__main__":
    s = run("refit", [
        ({"people": k, "null": n, "attack": r}, B(behaviour=p, attacker=Attacker(ratio=r)), n)
        for k, p in PEOPLE.items()
        for n, r in [("none", r) for r in (0, 0.01, 0.05, 0.10, 0.25)] + [("shuffle_failures", 0)]])
    show(s, ["people", "null"], "attack")
    show(s[(s.attack == 0) & (s.null == "none")], ["people"], "grouping", where="true == true")
    s = run("refit_scale", [
        ({"people": k, "users": 1_000_000}, B(behaviour=p, users=1_000_000), "none")
        for k, p in PEOPLE.items()], seeds=10, workers=4)
    show(s, ["people"], "users")
