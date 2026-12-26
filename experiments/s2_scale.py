"""E3 on simulator B: does a bigger site help when there is no attack?"""
from stage2 import B, run, show

if __name__ == "__main__":
    s = run("s2_scale", [({"accounts": n}, B(users=n), "none") for n in (30_000, 100_000, 300_000, 1_000_000)])
    show(s, "accounts", "grouping", where="sites > 0")
    show(s, "accounts", "grouping", where="sites > 0", value="answered")
    s = run("s2_scale_largest", [({"accounts": 3_000_000}, B(users=3_000_000), "none")], seeds=5, workers=4)
    show(s, "accounts", "grouping", where="sites > 0")
