"""Check and plot a post hoc gripper-opening diagnostic on locked policies."""
import argparse
import csv
import importlib.util
from math import degrees, isclose
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parent
MODELS = ("R4C", "R4F", "A", "B", "C")


def read(name):
    with (ROOT / (name + ".csv")).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def support():
    """Compare the availability of windows ending before the main closure."""
    rows = read("open-support")
    table = {(r["split"], r["source"], r["band"]): r for r in rows}
    assert len(table) == len(rows) == 21
    for (split, source, band), r in table.items():
        counts = [int(r[k]) for k in ("unique_retained", "unique_later_missing", "unique_later_spacing")]
        assert sum(counts) == int(r["unique_gt5"]) <= int(r["open_gt5"])
        assert int(r["open_gt5"]) <= int(r["open_gt1"]) <= int(r["windows"])
        assert sum(int(table[split, source, b]["windows"]) for b in ("low", "middle", "wide")) == int(r["before"])
        if source == "R2Q":
            assert counts[0] == int(table[split, "R2", band]["open_gt5"])
        if source in ("A_draws", "B_draws"):
            assert int(r["open_gt5"]) == 3 * int(table[split, "R2", band]["open_gt5"])
        if band == "low":
            print(split, source, "opened", r["open_gt5"], "of", r["windows"],
                  "from", r["episodes_gt5"], "episodes")


    grid = read("grid-events")
    assert {r["cell"] for r in grid} == set("ABCDEF")
    assert sum(int(r["used"]) for r in grid) == 17
    for source in ("R2", "R2Q"):
        for row in grid:
            for event in ("start", "close", "release"):
                episodes = int(row[f"{source}_{event}_episodes"])
                assert int(row[f"{source}_complete"]) <= episodes <= int(row["used"])
                assert episodes <= int(row[f"{source}_{event}"])
        print(source, "complete grid episodes", sum(int(r[source + "_complete"]) for r in grid))


def opening_schedule():
    """Find the first wide J6 target actually sent to the simulated controller.

    Each target interval spans 48 solver steps. The closest-position time is
    stored at the end of a step. A new interval beginning there is still future.
    """
    poses = read("../M2-037/alignment")
    archived = read("../M2-037/simulated_commands")
    targets = {(m, i): [] for m in MODELS for i in range(18)}
    for row in archived:
        track = targets[row["model"], int(row["scene"])]
        assert int(row["index"]) == len(track)
        track.append(degrees(float(row["J6"])))
    marks = {(r["model"], int(r["scene"])): r for r in poses if r["model"] in MODELS}
    assert set(marks) == set(targets)
    for key, values in targets.items():
        row = marks[key]
        assert len(values) == 120
        tick = round(float(row["nearest_s"]) * 240)
        assert 0 < tick <= 5760
        last = (tick - 1) // 48
        first = next((i for i, a in enumerate(values) if a >= 47), None)
        timing = "never" if first is None else ("later" if first > last else "by_closest")
        yield dict(model=key[0], scene=key[1], tick=tick, active_slot=last, timing=timing,
                   first_slot=first, active_deg=values[last], prefix_peak_deg=max(values[:last+1]),
                   achieved_deg=float(row["angle_deg"]))


def timing_summary():
    """Count request timing relative to pre-contact alignment across the 18 shared scenes."""
    schedule = list(opening_schedule())
    for name in MODELS:
        trials = [r for r in schedule if r["model"] == name]
        assert len(trials) == 18
        counts = [sum(r["timing"] == k for r in trials)
                  for k in ("by_closest", "later", "never")]
        assert sum(counts) == 18
        print(name, "47 deg request by closest / later / never", counts, "at closest",
              sum(r["achieved_deg"] >= 47 for r in trials))


def verify():
    """Recompute the equal-episode onset contrast, separate from rollouts."""
    observations = read("onset-episodes")
    summary = read("onset-summary")
    assert {r["model"] for r in summary} == {"hold", "measured", *MODELS}
    assert len(observations) == 9 * len(summary) == 63
    for row in summary:
        block = [r for r in observations if r["model"] == row["model"]]
        assert len(block) == len({r["block"] for r in block}) == 9
        assert sum(int(r["pairs"]) for r in block) == 37
        for key in ("correct_order", "open_gt5", "control_gt5"):
            assert sum(int(r[key]) for r in block) == int(row[key])
        contrast = [float(r["open_deg"]) - float(r["control_deg"]) for r in block]
        assert sum(d > 0 for d in contrast) == int(row["correct_episodes"])
        assert isclose(mean(contrast), float(row["mean_by_episode_deg"]), abs_tol=1e-8)
        assert isclose(median(contrast), float(row["median_by_episode_deg"]), abs_tol=1e-8)
        print(row["model"], "paired contrast", round(mean(contrast), 3),
              "positive episodes", row["correct_episodes"])
    execution = [r for r in read("open-execution") if r["horizon_s"] == "24"]
    assert len(execution) == 90
    approach = read("approach")
    for model in MODELS:
        subset = [r for r in execution if r["model"] == model]
        assert {int(r["scene"]) for r in subset} == set(range(18))
        assert all(int(r["packets"]) == 24 for r in subset)
        observed = [float(r["observed_peak_deg"]) for r in subset]
        ref, = [r for r in approach if r["model"] == model and r["horizon"] == "24"]
        assert isclose(median(observed), float(ref["median_peak_deg"]), abs_tol=.00011)
        counts = [sum(float(r[k + "_peak_deg"]) >= 47 for r in subset)
                  for k in ("raw", "limited", "observed")]
        assert counts[-1] == int(ref["wide"])
        print(model, "reached 47 degrees, requested / limited / observed", counts)
    return observations, execution


def plot(observations, execution):
    spec = importlib.util.spec_from_file_location("style", ROOT.parent / "M2-036" / "figures.py")
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, (left, right) = style.plot_pair(
        "Can the policy start opening the gripper?",
        "M2-038    /    37 matched pairs in 9 validation episodes    /    separate 24 s rollouts in 18 paired scenes")
    groups = ("measured", *MODELS)
    for axis, items, rows, key in [
        (left, groups, observations, "contrast_deg"), (right, MODELS, execution, "observed_peak_deg")
    ]:
        for i, group in enumerate(items):
            values = [float(r[key]) for r in rows if r["model"] == group]
            positions = [i + .38 * (n / (len(values) - 1) - .5) for n in range(len(values))]
            axis.scatter(positions, values, s=22, color=style.COLORS.get(group, style.INK), alpha=.82)
            axis.plot([i - .25, i + .25], [median(values)] * 2, lw=2, color=style.INK)
        axis.set_xticks(range(len(items)), ["Data" if g == "measured" else g for g in items])
        axis.set_xlim(-.55, len(items) - .45)
    left.axhline(0, c=style.GREY, lw=.9, zorder=0)
    left.set_ylabel("Difference in predicted J6 change (°)")
    left.set_title("Opening minus earlier holding, by episode", fontsize=11.2, pad=12)
    right.set_title("Maximum executed opening, by scene", fontsize=11.2, pad=12)
    right.set_ylabel("J6 opening at 5 Hz (°)")
    right.set_ylim(0, 100)
    right.axhline(47, c=style.GREY, ls="--", lw=1, zorder=0)
    style.save(fig, "opening",
               "Bars show medians. The dashed line at 47° marks clearance at one reference pose. Neither measure is a grasp test.",
               ROOT)


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--plot", action="store_true")
    options.add_argument("--support-only", action="store_true")
    args = options.parse_args()
    support()
    timing_summary()
    if not args.support_only:
        panels = verify()
        if args.plot:
            plot(*panels)
