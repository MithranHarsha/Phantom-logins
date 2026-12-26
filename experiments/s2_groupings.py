"""E4: account, IP range or browser, with attackers who do and do not leave a clean group."""
from stage2 import A, Attacker, B, run, show

ATTACKERS = {
    "leaves some clean": {},
    "copies real users": {"ip_share": 1.0, "browsers": None},
}
if __name__ == "__main__":
    rows = []
    for how, kw in ATTACKERS.items():
        for r in (0, 0.05, 0.25):
            at = Attacker(ratio=r, **kw)
            rows += [
                ({"simulator": "A", "attacker": how, "attack": r}, A(r, at, estimation_days=7), "none"),
                ({"simulator": "B", "attacker": how, "attack": r}, B(attacker=at), "none"),
                ({"simulator": "B, managed offices", "attacker": how, "attack": r},
                 B(attacker=at, managed_offices=True), "none"),
            ]
    s = run("s2_groupings", rows)
    show(s, ["simulator", "attacker", "grouping"], "attack", where="sites > 0")
    show(s, ["simulator", "attacker", "grouping"], "attack", where="sites > 0", value="sd")
    print(s[s.answered < s.sites][["simulator", "attacker", "attack", "grouping", "answered"]].to_string())
