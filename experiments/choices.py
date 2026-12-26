"""Do our readings of the paper's open points change the answer?"""

from common import USERS, Config, hs19, run

VARIANTS = {
    "default": hs19.Settings(),
    "drop accounts with no success": hs19.Settings(no_success="drop"),
    "ties by volume": hs19.Settings(ties="volume"),
    "interval within 1%": hs19.Settings(max_half_width=0.01),
    "interval within 25%": hs19.Settings(max_half_width=0.25),
    "refuse if groups disagree": hs19.Settings(require_agreement=True),
    "10 groups": hs19.Settings(groups=10),
    "100 groups": hs19.Settings(groups=100, max_half_width=0.25),
}

if __name__ == "__main__":
    run("choices", [
        ({"users": u, "attack": r, "variant": v}, Config(concentration=c, attack_ratio=r), s, "none")
        for u, c in USERS.items() for r in (0, 0.25) for v, s in VARIANTS.items()
    ])
