"""E2 and E5 on simulator B: which behaviour creates the invented attack? No attack anywhere."""
from stage2 import B, Behaviour, run, show

PEOPLE = {
    "calibrated": Behaviour(),
    "fewer saved passwords": Behaviour(manager=0.12, saved_desktop=0.05, saved_mobile=0.5, typo=0.022),
    "no saved passwords": Behaviour(manager=0, saved_desktop=0, saved_mobile=0, typo=0.02),
    "same typing skill": Behaviour(typo_spread=0, forget_spread=0, typo=0.04),
    # Added after the first run, to explain why identical habits still gave 2%.
    "identical habits, uneven activity": Behaviour.identical(activity_shape=1.0, typo=0.03),
    "identical habits, even activity": Behaviour.identical(typo=0.03),
    "identical habits, uneven activity, no forgetting":
        Behaviour.identical(activity_shape=1.0, typo=0.05, forget_per_day=0.0),
}
if __name__ == "__main__":
    s = run("s2_causes", [
        ({"people": k, "null": n}, B(behaviour=p), n) for k, p in PEOPLE.items()
        for n in (("none", "shuffle_failures", "break_persistence") if k == "calibrated" else ("none",))])
    show(s, ["people", "null"], "grouping")
    show(s, ["people", "null"], "grouping", value="legit_failure_rate")
