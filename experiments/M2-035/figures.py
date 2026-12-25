"""Build the sampling and support figures solely from the released tables."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, StrMethodFormatter

ROOT = Path(__file__).resolve().parent
INK, BLUE, GREEN, ORANGE, GREY = "#17344b", "#315f9e", "#007a72", "#b75124", "#607486"
COLORS = (BLUE, ORANGE, GREEN)
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.labelcolor": GREY, "axes.edgecolor": "#bdd0da",
    "xtick.color": INK, "ytick.color": GREY, "xtick.major.size": 0,
    "ytick.major.size": 0, "figure.facecolor": "white",
    "svg.hashsalt": "RoArm-2026", "svg.fonttype": "path",
})


def rows(name):
    with (ROOT / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pair(title, detail, size=(11.2, 4.9)):
    fig, axes = plt.subplots(1, 2, figsize=size)
    fig.subplots_adjust(left=.073, right=.97, top=.708, bottom=.22, wspace=.29)
    fig.text(.04, .89, title, size=17, weight="bold")
    fig.text(.04, .818, detail, color=GREY, size=10.2)
    for ax in axes:
        ax.grid(axis="y", lw=.65, color="#dce6ec")
        ax.set_axisbelow(True)
        ax.tick_params(pad=6)
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    return fig, axes


def finish(fig, name, note):
    fig.text(.04, .048, note, fontsize=9, color=GREY)
    for ext in ("svg", "png"):
        (ROOT / "figures").mkdir(exist_ok=True)
        fig.savefig(ROOT / "figures" / f"{name}.{ext}", dpi=210,
                    metadata={"Date": None} if ext == "svg" else {})
    plt.close(fig)


def groups(ax, legend, columns, palette=COLORS):
    """Clustered columns with counts. Labels on the marks carry the units."""
    step = .77 / len(columns)
    for j, (label, values) in enumerate(columns.items()):
        x = [i + step * (j - (len(columns) - 1) * .5) for i in range(len(legend))]
        bars = ax.bar(x, values, width=step * .90, color=palette[j], label=label)
        ax.bar_label(bars, labels=[f"{n:,}" for n in values], padding=3, fontsize=9)
    ax.set_xticks(range(len(legend)), legend)
    ax.legend(ncol=len(columns), loc="lower center", bbox_to_anchor=(.5, .993),
              frameon=False, handlelength=1.0, columnspacing=1.5, prop={"size": 9})


def sampling():
    data = [r for r in rows("pairing") if r["cohort"] == "n24"]
    fig, (a, b) = pair("Frame selection changes how many action windows survive",
                       "M2-035   /   24 phone demonstrations   /   9,809 scheduled slots   /   before retry and release exclusions")
    names = ["R0\nRecorded", "R1\nFull sequence", "R2\nTime cutoff"]
    rates = [int(r["valid"]) / int(r["slots"]) for r in data]
    bars = a.bar(range(3), rates, color=COLORS, width=.61)
    a.bar_label(bars, labels=[f"{r:.2%}" for r in rates], padding=4, fontsize=10, weight="bold")
    a.set_xticks(range(3), names)
    a.set_ylim(0, 1.175)
    a.set_yticks([0, .25, .5, .75, 1])
    a.yaxis.set_major_formatter(PercentFormatter(1))
    a.set_title("Paired observations", size=11, pad=12)
    groups(b, ["One step", "Five steps", "Ten steps"],
           {r["version"]: [int(r[x]) for x in ["w1", "w5", "w10"]] for r in data})
    b.set_ylim(0, 10400)
    b.set_ylabel("Window starts")
    finish(fig, "sampling", "R1 uses later information. R2 requires both host timestamps by feedback receipt. Actual buffer arrival was unavailable.")


def support():
    groups_by_id = {r["reference"]: r for r in rows("coverage")}
    data = [groups_by_id[k] for k in ["h6", "merged", "train_seen"]]
    names = ["Original R0", "Pooled R0", "Training R2"]
    fig, (a, b) = pair("Wider joint ranges still leave gaps in local support",
                       "M2-035   /   the same 1,341 historical action starts   /   R0 uses eligible edges, R2 uses the final training windows")
    groups(a, ["J3", "J4", "J6"],
           {name: [int(r[j + "_outside"]) for j in ["J3", "J4", "J6"]] for name, r in zip(names, data)})
    groups(b, ["One episode", "Two episodes"],
           {name: [int(r[k]) for k in ["within5", "two_episodes_within5"]] for name, r in zip(names, data)})
    a.set_ylabel("Outside the training range")
    b.set_ylabel("Within 5° of at least")
    for ax in (a, b):
        ax.set_ylim(0, 950)
    finish(fig, "support", "Distance is the root mean square across six angles. Counts refer to states, not independent trials. R2 retains 23 episodes.")


if __name__ == "__main__":
    sampling()
    support()
