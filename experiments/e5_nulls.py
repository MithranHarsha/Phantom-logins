"""E5: no attack anywhere. Which ingredient creates the invented one?"""

from common import USERS, Config, hs19, run

if __name__ == "__main__":
    run("e5_nulls", [
        ({"users": u, "null": null}, Config(concentration=USERS[u]), hs19.Settings(), null)
        for u, null in [
            ("realistic", "none"), ("realistic", "shuffle_failures"),
            ("realistic", "break_persistence"), ("identical", "none"),
        ]
    ])
