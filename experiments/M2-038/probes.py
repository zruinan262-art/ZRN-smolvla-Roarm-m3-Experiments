"""Recalculate event counts, paired image effects and latency from aggregate tables.

Usage: python3 probes.py [--plot]. No inference, training or hardware access.
"""
import argparse
from collections import defaultdict
import csv
import importlib.util
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
POLICIES = ("R4C", "R4F", "A", "B", "C")
BASELINES = ("hold", "velocity")


def read(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def same(a, b):
    assert math.isclose(float(a), float(b), abs_tol=2.e-5, rel_tol=1.e-5), (a, b)


def bins(name, fields):
    grouped = defaultdict(list)
    for row in read(name):
        grouped[tuple(row[k] for k in fields)].append(row)
    return grouped


def pool(items, quantity, size):
    sizes = [int(row[size]) for row in items]
    values = [float(row[quantity]) for row in items]
    return np.average(values, weights=sizes)


def period_audit():
    """Rebuild window- and episode-weighted means from teacher-forced blocks."""
    results = read("periods.csv")
    by_group = bins("period-blocks.csv", ["model", "period"])
    assert len(results) == len(by_group) == 24
    expected = {(m, str(k)) for m in ("hold", *POLICIES) for k in (1, 2, 3, 5)}
    assert set(by_group) == {(r["model"], r["period"]) for r in results} == expected
    counts = None
    for row in results:
        group = by_group[row["model"], row["period"]]
        n = sum(int(r["n"]) for r in group)
        assert n == int(row["n"]) == 201
        assert int(row["updates"]) == math.ceil(5 / int(row["period"]))
        sizes = {r["block"]: int(r["n"]) for r in group}
        assert len(sizes) == len(group) == int(row["episodes"]) == 9
        if counts is None:
            counts = sizes
        assert counts == sizes
        same(sum(float(r["abs_error_deg"]) for r in group) / (30 * n), row["mae_deg"])
        same(sum(float(r["abs_j6_deg"]) for r in group) / (5 * n), row["j6_mae_deg"])
        same(math.sqrt(sum(float(r["squared_error_deg2"]) for r in group) / (30 * n)), row["rms_deg"])
        same(np.mean([float(r["abs_error_deg"]) / (30 * int(r["n"])) for r in group]), row["equal_episode_mae"])
    print("Checked four update intervals on a common set of 201 windows from nine episodes.")


def event_audit():
    data = bins("event-blocks.csv", ["group", "source", "event"])
    summary = read("event-metrics.csv")
    assert len(data) == len(summary) == 6 * 3 * 2
    by_phase = {}
    for r in summary:
        key = r["group"], r["source"], r["event"]
        block = data[key]
        assert len(set(p["block"] for p in block)) == len(block) == int(r["episodes"])
        n = sum(int(p["windows"]) for p in block)
        sign = sum(int(p["sign_matches"]) for p in block)
        assert int(r["windows"]) == n and sign == int(r["direction_correct"])
        assert 0 <= int(r["above_1_deg_correct"]) <= sign <= n
        assert sum(int(p["above_1_deg_correct"]) for p in block) == int(r["above_1_deg_correct"])
        for field in ("measured_k5_deg", "predicted_k5_deg"):
            same(r[field], pool(block, field, "windows"))
        same(r["J6_mae_deg"], pool(block, "J6_mae_deg", "windows"))
        same(r["mean_J6_mae_by_episode"], np.mean([float(b["J6_mae_deg"]) for b in block]))
        same(r["mean_direction_by_episode"],
             np.mean([int(p["sign_matches"]) / int(p["windows"]) for p in block]))
        by_phase[key] = r
    for model in ("hold", *POLICIES):
        for phase in ["close", "release"]:
            old, new, combined = [by_phase[model, name, phase] for name in ("R2", "extra", "R2Q")]
            for k in ("windows", "direction_correct", "above_1_deg_correct"):
                assert int(old[k]) + int(new[k]) == int(combined[k])
            for k in ("measured_k5_deg", "predicted_k5_deg", "J6_mae_deg"):
                same(pool([old, new], k, "windows"), combined[k])
        for name, size in (("R2", 38), ("extra", 114), ("R2Q", 152)):
            assert sum(int(by_phase[model, name, phase]["windows"])
                       for phase in ("close", "release")) == size
    print("Verified closure and release aggregates across 152 common event windows.")


def paired_events():
    """Bootstrap paired J6 MAE differences across episodes, never individual windows."""
    by_key = bins("event-blocks.csv", ["event", "source", "group"])
    comparisons = [("B", "A"), ("C", "B"), ("C", "hold"), ("C", "R4C")]
    for phase in ("close", "release"):
        groups = {}
        counts = {}
        for key in ("hold", *POLICIES):
            rows = by_key[phase, "R2Q", key]
            values = {r["block"]: float(r["J6_mae_deg"]) for r in rows}
            sizes = {r["block"]: int(r["windows"]) for r in rows}
            if key == "hold":
                counts = sizes
            assert counts == sizes and len(values) == len(rows)
            groups[key] = np.array([values[b] for b in sorted(counts)])
        n = len(counts)
        assert n > 1
        draws = np.random.default_rng(8038).integers(n, size=(10_000, n))
        for one, other in comparisons:
            d = groups[one] - groups[other]
            lower, upper = np.quantile(d[draws].mean(axis=1), [.025, .975])
            yield dict(event=phase, comparison=f"{one} minus {other}", episodes=n,
                       first_lower=int((d < 0).sum()), mean_deg=float(d.mean()),
                       low_deg=float(lower), high_deg=float(upper))


def trend_audit():
    cases = bins("trend-blocks.csv", ["panel", "section", "group"])
    table = {}
    for row in read("trend.csv"):
        key = row["panel"], row["section"], row["group"]
        assert key not in table
        table[key] = row
        items = cases[key]
        count = sum(int(r["n"]) for r in items)
        hits = sum(int(r["hits"]) for r in items)
        assert len(items) == len({r["block"] for r in items}) == int(row["episodes"])
        assert hits == int(row["hits"]) and count == int(row["n"])
        assert 0 <= hits <= count <= int(row["eligible"]) <= int(row["base"])
        for name in ("mae", "k1", "k5", "j6_k1", "j6_k5"):
            same(row[name], pool(items, name, "n"))
        same(row["macro_rate"], np.mean([int(r["hits"]) / int(r["n"]) for r in items]))
        same(row["macro_mae"], np.mean([float(r["mae"]) for r in items]))
    assert set(cases) == set(table)
    for (panel, section, model), r in table.items():
        ref = table[panel, section, "hold"]
        assert (r["n"], r["episodes"]) == (ref["n"], ref["episodes"])
        if section in {"close", "release"}:
            left, right = [table[panel, section + key, model] for key in ("_prior", "_no_prior")]
            for item in ("n", "hits"):
                assert int(r[item]) == int(left[item]) + int(right[item])
    assert all(int(table["R2", "all", g]["n"]) == 602 for g in POLICIES + BASELINES)
    print("Verified", len(table), "trajectory trend strata.")
    return table


def view_audit():
    blocks = bins("view-blocks.csv", ["model", "variant", "measure"])
    rows = read("view-response.csv")
    assert len(blocks) == len(rows) == 3 * 4 * 5
    for row in rows:
        key = row["model"], row["variant"], row["measure"]
        cases = sorted(blocks[key], key=lambda b: b["block"])
        assert int(row["n"]) == 27 and len(cases) == int(row["episodes"]) == 9
        assert len({b["block"] for b in cases}) == 9
        means = np.asarray([float(b["mean"]) for b in cases])
        draws = np.random.default_rng(8038).choice(means, size=(10000, len(means)))
        lo, hi = np.quantile(draws.mean(axis=1), [.025, .975])
        for k, x in (("lo", lo), ("hi", hi), ("mean", means.mean())):
            same(row[k], x)
        if row["variant"] == "recorded" and row["measure"] != "mae_deg":
            same(row["mean"], 0)
    fields = ["model", "pose", "axis", "seed"]
    responses = bins("../M2-037/response.csv", fields)
    factors = bins("view-factors.csv", fields)
    assert len(factors) == 60 and factors.keys() == responses.keys()
    for k, group in factors.items():
        assert len(group) == 1 and len(responses[k]) == 1
        a, b = group[0], responses[k][0]
        x = float(a["front_only_mm"])
        y = float(a["wrist_only_mm"])
        xy = float(a["both_mm"])
        same(a["R"], b["R"])
        same(a["R"], xy / 40)
        same(a["front_R"], (x + xy - y) / 80)
        same(a["wrist_R"], (y + xy - x) / 80)
        same(a["interaction"], (xy - x - y) / 40)
        if int(a["same_wrist"]):
            same(y, 0)
            same(a["wrist_R"], 0)
    print("Verified 27 matched validation images and 60 crossed simulation probes.")


def timing_audit():
    times = bins("timings.csv", ["model"])
    assert {key[0] for key in times} == set(POLICIES)
    for r in read("latency.csv"):
        measured = np.array([float(t["seconds"]) for t in times[r["model"],]])
        assert len(measured) == int(r["measured"]) == 9
        assert int(r["above_1s"]) == int((measured > 1.).sum())
        assert float(r["max_abs_difference_rad"]) < .0001
        same(r["mean_s"], measured.mean())
        same(r["median_s"], np.median(measured))
        same(r["p95_s"], np.quantile(measured, .95))
    print("Verified 45 single-window timings, excluding warm-ups.")


def plot(t):
    source = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("portfolio_style", source)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, axes = style.plot_pair("Can a policy anticipate gripper motion?",
                                "M2-038   /   Validation windows with a measured change larger than 5°   /   Correct sign and amplitude above 5°",
                                (11.7, 5.6))
    fig.subplots_adjust(left=.074, bottom=.23, wspace=.205, top=.69)
    models = ("velocity", *POLICIES)
    for axis, phase, title in zip(axes, ("close", "release"), ("Closing", "Releasing")):
        axis.set_title(title, fontsize=11.5, weight="bold", loc="left", pad=10)
        for j, (suffix, label, color) in enumerate([
            ("_no_prior", "No recent cue", style.COLORS["C"]),
            ("_prior", "Already moving", style.COLORS["A"]),
        ]):
            records = [t["R2Q_events", phase + suffix, m] for m in models]
            n = int(records[0]["n"])
            rates = [100 * int(r["hits"]) / n for r in records]
            marks = axis.bar(np.arange(len(models)) + (j - .5) * .415, rates, width=.38,
                             label=f"{label} (n={n})", color=color)
            axis.bar_label(marks, labels=[r["hits"] for r in records], padding=3, fontsize=9)
        axis.set_xticks(range(len(models)), ["Velocity", *POLICIES])
        axis.set_ylim(0, 134)
        axis.set_yticks(np.arange(0, 101, 25))
        axis.legend(loc="upper center", frameon=False, ncol=2, fontsize=8.8)
        axis.set_ylabel("Detected (%)")
    style.save(fig, "timing", "Labels show detection counts. A recent cue requires a change over 1° in the target direction in the preceding interval.",
               ROOT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plot", action="store_true")
    args = cli.parse_args()
    period_audit()
    event_audit()
    for contrast in paired_events():
        print(contrast)
    trend = trend_audit()
    view_audit()
    timing_audit()
    if args.plot:
        plot(trend)
