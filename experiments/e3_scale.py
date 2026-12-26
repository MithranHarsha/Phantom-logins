"""E3: does more data help? Memory limits the largest size, so it uses fewer workers."""

from common import USERS, Config, hs19, run

SIZES = [10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000]

if __name__ == "__main__":
    run("e3_scale", [
        ({"users": u, "accounts": n, "estimation_days": e, "attack": r},
         Config(users=n, concentration=c, estimation_days=e, attack_ratio=r), hs19.Settings(), "none")
        for n in SIZES for u, c in USERS.items() for e in (1, 7) for r in (0, 0.25)
    ], workers=6)
    run("e3_largest", [
        ({"users": u, "accounts": 10_000_000, "estimation_days": 1, "attack": 0},
         Config(users=10_000_000, concentration=c), hs19.Settings(), "none")
        for u, c in USERS.items()
    ], workers=3, seeds=5)
