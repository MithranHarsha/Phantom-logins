"""E1 on simulator B, and simulator A again at the corrected activity level."""
from stage2 import A, Attacker, B, Behaviour, run, show

RATIOS = [0, 0.01, 0.05, 0.10, 0.25, 0.50]
PEOPLE = {
    "calibrated": Behaviour(),
    "busy (2 a day)": Behaviour(sessions_per_day=1.93),
    "identical, busy": Behaviour.identical(sessions_per_day=1.93, typo=0.05),
}
if __name__ == "__main__":
    s = run("s2_recovery_b", [
        ({"users": u, "ranking_days": d, "attack": r},
         B(behaviour=p, ranking_days=d, attacker=Attacker(ratio=r)), "none")
        for u, p in PEOPLE.items() for d in (7, 28) for r in RATIOS])
    show(s, ["users", "ranking_days"], "attack")
    show(s, ["users", "ranking_days"], "attack", value="groups_agree")
    s = run("s2_recovery_a_sparse", [
        ({"users": u, "ranking_days": d, "attack": r},
         A(r, concentration=c, logins_per_day=0.28, ranking_days=d, estimation_days=7), "none")
        for u, c in (("realistic", 8.0), ("identical", None)) for d in (7, 28, 90) for r in RATIOS])
    show(s, ["users", "ranking_days"], "attack")
