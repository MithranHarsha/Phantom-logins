"""The main figure, drawn from saved results. No simulation is run."""
import matplotlib
import pandas as pd
from common import RESULTS, ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
REPORTED, TRUE = "#257de0", "#f47230"
SITES = {
    "no attack, users differ": "No attack,\nusers differ a lot",
    "some attack, users differ less": "Some attack,\nusers differ less",
    "more attack, users identical": "More attack,\nusers identical",
}


def style(ax):
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, colors=MUTED, labelsize=10)
    ax.set_axisbelow(True)


def main():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"], "text.color": INK})
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.9), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.42})
    fig.subplots_adjust(left=0.07, right=0.97, top=0.76, bottom=0.14)

    d = pd.read_csv(RESULTS / "s2_recovery_b_summary.csv")
    d = d[(d.users == "calibrated") & (d.ranking_days == 28) & (d.grouping == "account") & (d.true < 0.11)]
    x, y = d.true * 100, d.reported * 100
    a.plot([0, 10], [0, 10], color=TRUE, lw=2, ls=(0, (4, 3)))
    a.plot(x, y, color=REPORTED, lw=2, marker="o", ms=8, mec="white", mew=1.5, clip_on=False, zorder=3)
    a.annotate("Correct answer", (7.3, 7.3), (4.1, 8.6), fontsize=10.5, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    a.annotate("Method's report", (8, (y.iloc[-1] + y.iloc[-2]) / 2 + 0.35), (7.0, 3.6), fontsize=10.5, arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    a.annotate(f"Reports {y.iloc[0]:.1f}%\nwhen there is no attack", (0, y.iloc[0]), (0.35, 5.5), fontsize=10.5, fontweight="bold",
               arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8})
    a.set(xlim=(0, 10.3), ylim=(0, 10.3), xticks=range(0, 11, 2), yticks=range(0, 11, 2))
    a.xaxis.set_major_formatter("{x:.0f}%")
    a.yaxis.set_major_formatter("{x:.0f}%")
    a.grid(axis="y", color=GRID, lw=0.8)
    a.set_xlabel("True attack ratio", color=MUTED, fontsize=10.5)
    a.set_title("It sees attacks that are not there", loc="left", fontsize=12.5, fontweight="bold", pad=26)
    a.text(0, 1.035, "Reported attack ratio, realistic simulated users", transform=a.transAxes, color=MUTED, fontsize=10)
    style(a)

    t = pd.read_csv(RESULTS / "s3_twins_summary.csv", index_col="site").loc[list(SITES)]
    for row, (_, s) in enumerate(t.iterrows()):
        b.plot([s.true * 100, s.reported * 100], [row, row], color="#cfcfcf", lw=2, zorder=1)
        for value, colour in ((s.true, TRUE), (s.reported, REPORTED)):
            b.scatter(value * 100, row, s=95, color=colour, ec="white", lw=1.5, zorder=3, clip_on=False)
            side = 1 if value == max(s.true, s.reported) else -1  # label on the outer side
            b.text(value * 100 + side * 0.22, row, f"{value * 100:.1f}%", ha="left" if side > 0 else "right", va="center", fontsize=10.5)
    b.set(xlim=(-1.1, 7.8), ylim=(2.5, -0.5), xticks=range(0, 8, 2), yticks=range(3))
    b.set_yticklabels(SITES.values())
    b.xaxis.set_major_formatter("{x:.0f}%")
    b.grid(axis="x", color=GRID, lw=0.8)
    b.set_xlabel("Attack ratio", color=MUTED, fontsize=10.5)
    b.set_title("Three different truths, one set of counts", loc="left", fontsize=12.5, fontweight="bold", pad=26)
    b.text(0, 1.035, "Login counts at these sites follow the same distribution", transform=b.transAxes, color=MUTED, fontsize=10)
    style(b)
    b.tick_params(axis="y", labelcolor=INK)

    dots = [plt.Line2D([], [], marker="o", ls="", ms=9, color=c) for c in (TRUE, REPORTED)]
    fig.legend(dots, ["True", "Reported by the 2019 method, accounts grouped"], loc="upper left", bbox_to_anchor=(0.06, 0.985),
               ncols=2, frameon=False, fontsize=10.5, handletextpad=0.3, columnspacing=1.8)
    out = ROOT / "figures" / "main.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=180, facecolor="white", metadata={"Software": None})
    print(out)


if __name__ == "__main__":
    main()
