"""How long must differences between users last? No attack anywhere."""
from stage2 import A, B, run, show

if __name__ == "__main__":
    s = run("s2_persistence_a", [({"kept": k}, A(persistence=k, estimation_days=7), "none")
                                 for k in (0, 0.1, 0.25, 0.5, 0.75, 1.0)])
    show(s, "kept", "grouping")
    s = run("s2_persistence_b", [({"gap_days": g}, B(gap_days=g), "none") for g in (0, 30, 90, 180)])
    show(s, "gap_days", "grouping")
