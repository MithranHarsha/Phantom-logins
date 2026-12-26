"""Added after s2_causes: do short-lived spells of trouble also create an invented attack?

People here have identical habits and activity. Only recent events differ between them.
"""
from stage2 import B, Behaviour, run, show

if __name__ == "__main__":
    s = run("s2_temporary", [
        ({"gap_days": g}, B(behaviour=Behaviour.identical(typo=0.03), gap_days=g), "none")
        for g in (0, 14, 30, 60)])
    show(s, "gap_days", "grouping")
