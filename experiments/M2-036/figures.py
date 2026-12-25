"""Draw round-five training and motion errors from the published ledgers."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
INK, GREY = "#17344b", "#607486"
COLORS = {"A": "#315f9e", "B": "#007a72", "C": "#bc5528", "R4C": "#8175a9",
          "R4F": "#98557a", "hold": "#73828e", "geometry": "#172e47"}
LABELS = {"A": "A  Absolute", "B": "B  Delta", "C": "C  Resampled",
          "R4C": "Round 4 C", "R4F": "Round 4 F", "hold": "Hold", "geometry": "Geometry"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.labelcolor": GREY, "axes.edgecolor": "#bdd0da",
    "xtick.color": INK, "ytick.color": GREY, "xtick.major.size": 0,
    "ytick.major.size": 0, "figure.facecolor": "white",
    "svg.hashsalt": "RoArm-2026", "svg.fonttype": "path",
})


def read(filename):
    with (ROOT / filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def plot_pair(title, caption, shape=(11.3, 5.2)):
    fig, axes = plt.subplots(1, 2, figsize=shape)
    fig.subplots_adjust(left=.081, right=.966, top=.712, bottom=.226, wspace=.29)
    fig.text(.04, .893, title, size=17, weight="bold")
    fig.text(.04, .815, caption, color=GREY, size=10.3)
    for ax in axes:
        ax.grid(axis="y", lw=.7, color="#dce6ec")
        ax.set_axisbelow(True)
        ax.tick_params(pad=6)
    return fig, axes


def save(fig, name, note, root=ROOT):
    fig.text(.04, .047, note, fontsize=9.1, color=GREY)
    folder = root / "figures"
    folder.mkdir(exist_ok=True)
    fig.savefig(folder / f"{name}.svg", metadata={"Date": None})
    fig.savefig(folder / f"{name}.png", dpi=210)
    plt.close(fig)


def training():
    log, panel = read("training.csv"), read("selection.csv")
    settings = json.loads((ROOT / "config.json").read_text())
    length = settings["updates_per_epoch"]
    fig, (a, b) = plot_pair("Training exposure and validation error",
                             "M2-036   /   23 training episodes   /   1,515 distinct five-step windows   /   89 validation windows across 9 episodes")
    for name in "ABC":
        series = [r for r in log if r["group"] == name]
        checks = [r for r in panel if r["group"] == name]
        color = COLORS[name]
        # Non-overlapping groups of 20 updates within each epoch. Log scale
        # preserves the steep early fall without hiding late-stage differences.
        xs, ys = [], []
        for offset in range(0, len(series), length):
            subset = series[offset:offset + length]
            for i in range(0, len(subset), 20):
                batch = subset[i:i + 20]
                xs.append(np.mean([float(t["step"]) for t in batch]))
                ys.append(np.average([float(t["loss"]) for t in batch],
                                     weights=[int(t["n"]) for t in batch]))
        ls = "--" if name == "C" else "-"
        a.plot(xs, ys, lw=1.75, color=color, label=LABELS[name], ls=ls)
        b.plot([int(c["step"]) for c in checks], [float(c["panel_mae"]) for c in checks],
               color=color, marker="o", markersize=4, lw=1.8, ls=ls)
        for item in checks:
            if item["selected"] == "True":
                b.scatter(int(item["step"]), float(item["panel_mae"]), edgecolor=color,
                          facecolor="white", marker="D", s=63, zorder=5, lw=1.7)
    a.set_yscale("log")
    b.set_ylim(bottom=0)
    a.set_title("Flow loss by update block · log scale", fontsize=11, pad=12)
    b.set_title("Joint MAE on the fixed panel (°)", fontsize=11, pad=12)
    for ax in (a, b):
        ax.set_xlim(-45, 3 * length + 45)
        ax.set_xticks([0, length, 2 * length, 3 * length])
        ax.set_xlabel("Optimizer update")
    a.legend(loc="best", frameon=True, facecolor="white", edgecolor="none", fontsize=9)
    save(fig, "training", "Diamonds mark validation selections. A and B use different target scales. C shares its parent’s first epoch.")


def paired():
    """Show equal-episode comparisons and phase-conditioned (micro) errors."""
    records = [r for r in read("metrics.csv") if r["panel"] == "all" and r["split"] == "validation"]
    index = {(r["model"], r["phase"]): r for r in records}
    order = [name for name in ("hold", "R4C", "R4F", "A", "B", "C") if (name, "all") in index]
    fig, (a, b) = plot_pair("Action error depends on the motion phase",
                             "M2-036   /   604 validation windows   /   9 episodes   /   average absolute angle error across five future steps")
    xpos = np.arange(len(order))
    for i, (field, key) in enumerate([("stationary", "Stationary"), ("moving", "Motion")]):
        values = [float(index[name, field]["mae_deg"]) for name in order]
        count = index[order[0], field]["n"]
        bars = a.bar(xpos + (i - .5) * .37, values, .34, color=["#8fbacf", "#315f9e"][i],
                     label=f"{key} (n = {count})")
        a.bar_label(bars, fmt="%.1f", padding=3, fontsize=8)
    a.set_ylim(top=a.get_ylim()[1] * 1.17)
    a.set_xticks(xpos, ["Hold" if x == "hold" else x for x in order])
    a.set_ylabel("Mean joint error (°)")
    a.legend(loc="lower center", ncol=2, bbox_to_anchor=(.5, 1.), frameon=False, fontsize=9)
    blocks = [r for r in read("blocks.csv") if r["split"] == "validation" and r["panel"] == "all"]
    base = {r["alias"]: float(r["mae_deg"]) for r in blocks if r["model"] == "hold"}
    for i, name in enumerate(order[1:]):
        diff = [float(r["mae_deg"]) - base[r["alias"]] for r in blocks if r["model"] == name]
        b.scatter(i + np.linspace(-.14, .14, len(diff)), diff, color=COLORS[name], s=23,
                  alpha=.72, edgecolor="white", lw=.4, zorder=4)
        b.plot([i - .26, i + .26], [np.mean(diff)] * 2, color=INK, lw=2.2, zorder=5)
    b.axhline(0, lw=.95, color=INK)
    b.set_xlim(-.6, len(order) - 1.4)
    b.set_xticks(range(len(order) - 1), order[1:])
    b.set_title("Error relative to holding the current pose", size=10.6, pad=12)
    b.set_ylabel("Model minus hold (°)")
    save(fig, "motion", "Dots represent paired episodes. Bars across the dots give the mean. A negative difference favors the learned policy.")


if __name__ == "__main__":
    training()
    paired()
