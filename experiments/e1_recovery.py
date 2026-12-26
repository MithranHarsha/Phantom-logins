"""E1: reported against true attack ratio."""

from common import USERS, Config, hs19, run

RATIOS = [0, 0.01, 0.02, 0.05, 0.10, 0.25, 0.50]

if __name__ == "__main__":
    run("e1_recovery", [
        ({"users": u, "ranking_days": d, "attack": r},
         Config(concentration=c, ranking_days=d, attack_ratio=r), hs19.Settings(), "none")
        for u, c in USERS.items() for d in (1, 7, 28) for r in RATIOS
    ])
