"""Which version of simulator B's users a script runs on.

With no flag: the first version, 48% of whom never fail. With --refit: the versions fitted to
the published 33%, saved under names starting with "refit_".
"""
import json
import sys

from common import RESULTS

from phantom_logins.sim.behavioural import Behaviour

REFIT = "--refit" in sys.argv
PREFIX = "refit_" if REFIT else ""
FITS = {k: Behaviour(**v["settings"])
        for k, v in json.loads((RESULTS / "calibration_never_fail.json").read_text()).items() if k != "published"}
MAIN = FITS["a bit of each"] if REFIT else Behaviour()
OTHERS = {k: v for k, v in FITS.items() if k != "a bit of each"} if REFIT else {}
