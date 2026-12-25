"""Verify the reference-level summaries and display the paired contrasts."""
import argparse
import csv
import math
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
ANCHORS = ["visible_failure", "first_close_of_decisive_attempt"]


def data(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify():
    blocks = data("peers.csv")
    for r in data("peers-summary.csv"):
        key = r["analysis"]
        cohort = [b for b in blocks if key.startswith(b["anchor"])
                  and not (key.endswith("omit_uncertain_success") and int(b["uncertain_ref"]))]
        assert int(r["pairs"]) == sum(int(b["pairs"]) for b in cohort)
        assert int(r["success_references"]) == len(cohort)
        assert int(r["failures_sustained"]) == sum(int(b["sustained_failures"]) for b in cohort)
        assert int(r["reference_sustained"]) == sum(int(b["sustained_success"]) for b in cohort)
        assert int(r["phase_eligible_pairs"]) == sum(int(b["marked_pairs"]) for b in cohort)
        assert int(r["phase_eligible_successes"]) == sum(bool(int(b["marked_pairs"])) for b in cohort)
        assert int(r["references_with_larger_failure_distance"]) == sum(float(b["difference_deg"]) > 0 for b in cohort)
        for field, column in (("difference_median_deg", "difference_deg"),
                              ("failure_median_deg", "failure_deg"),
                              ("matched_median_deg", "reference_deg"),
                              ("same_phase_difference_median_deg", "phase_filtered_deg")):
            values = [float(b[column]) for b in cohort if b[column]]
            assert math.isclose(float(r[field]), median(values), abs_tol=1.e-9)
        print(key, len(cohort), "references, median difference",
              round(float(r["difference_median_deg"]), 3), "degrees")
    return blocks


def plot(blocks):
    import importlib.util
    stylefile = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("style", stylefile)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, axes = style.plot_pair("Can distance to expert states distinguish a failed approach?",
                                "M2-038   /   failure minus matched success   /   nearest six-joint RMS distance in the preceding 2 s")
    bound = max(abs(float(b[k])) for b in blocks for k in ["difference_deg", "phase_filtered_deg"] if b[k])
    for index, (axis, anchor) in enumerate(zip(axes, ANCHORS)):
        records = [b for b in blocks if b["anchor"] == anchor]
        for x, name in enumerate(("difference_deg", "phase_filtered_deg")):
            a = [float(b[name]) for b in records if b[name]]
            xx = [x + .32 * (k / (len(a) - 1) - .5) for k in range(len(a))]
            axis.scatter(xx, a, s=26, color=("#27639e", "#00786d")[x], alpha=.83, zorder=4)
            axis.plot([x - .24, x + .24], [median(a)] * 2, color=style.INK, lw=2.2, zorder=5)
        axis.axhline(0, color=style.INK, lw=.85)
        n = sum(bool(b["phase_filtered_deg"]) for b in records)
        axis.set_xticks([0, 1], [f"All phases\n{len(records)} references", f"Phase matched\n{n} references"])
        axis.set_xlim(-.55, 1.55)
        axis.set_ylim(-bound * 1.15, bound * 1.15)
        axis.set_title(["Before the observed failure", "Before closure onset"][index], size=11, pad=12)
    axes[0].set_ylabel("Paired distance difference (°)")
    style.save(fig, "peers",
               "One point per success reference. The solid bars show medians. Phase matching drops pairs with ambiguous phase labels.", ROOT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plot", action="store_true")
    results = verify()
    if parser.parse_args().plot:
        plot(results)
