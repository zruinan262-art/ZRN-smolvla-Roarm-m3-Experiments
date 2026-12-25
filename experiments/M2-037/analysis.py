"""Audit paired trials and quantify response to simulated target displacement.

No recorded robot states or model weights are needed to read these tables.
Only the nominal scenarios enter the main comparison.
"""
import argparse
from collections import Counter, defaultdict
import csv
import math
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent
ORDER = ("geometry", "R4C", "R4F", "A", "B", "C")
GATES = ("near", "between", "both", "stable", "lift", "pick", "placed")


def rows(name):
    with (ROOT / f"{name}.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wilson(k, n):
    """Descriptive 95% score interval. These trials reuse six target cells."""
    assert 0 <= k <= n and n > 0
    z = 1.95996398454
    p = k / n
    a = p + z * z / (2 * n)
    b = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, (a - b) / (1 + z * z / n)), min(1, (a + b) / (1 + z * z / n))


def compare():
    grid = defaultdict(dict)
    for row in rows("trials"):
        if row["profile"] != "nominal":
            continue
        j = int(row["scene"])
        model = row["model"]
        assert model in ORDER and j not in grid[model]
        assert int(row["seed"]) == 803700 + j
        assert row["cell"] == "ABCDEF"[j % 6]
        assert all(int(row[k]) in (0, 1) for k in GATES)
        assert not int(row["placed"]) or (int(row["pick"]) and int(row["released"]) and int(row["settled"]))
        assert not int(row["pick"]) or (int(row["physical_grasp"]) and not row["veto"])
        grid[model][j] = row
    assert set(grid["geometry"]) == set(range(18))
    for name in ORDER:
        if name not in grid:
            continue
        panel = grid[name]
        assert set(panel) == set(range(18))
        totals = [sum(int(r[k]) for r in panel.values()) for k in GATES]
        lo, hi = wilson(totals[-2], 18)
        distances = [float(r["min_mm"]) for r in panel.values()]
        print(name, "gates", totals, f"median closest TCP {statistics.median(distances):.2f} mm",
              f"grasp interval [{lo:.3f}, {hi:.3f}]")
    return grid


def check_diagnostics(grid):
    commands = Counter()
    for entry in rows("simulated_commands"):
        sid = (entry["model"], int(entry["scene"]))
        assert sid[0] in grid and sid[0] != "geometry"
        assert int(entry["index"]) == commands[sid]
        assert all(math.isfinite(float(entry["J" + str(i)])) for i in range(1, 7))
        commands[sid] += 1
    entries = rows("diagnostics")
    expected = {(k, j) for k in grid if k != "geometry" for j in grid[k]}
    assert set(commands) == expected and len(entries) == len(expected)
    seen = set()
    for item in entries:
        name, j = item["model"], int(item["scene"])
        trial = grid[name][j]
        assert (name, j) not in seen
        seen.add((name, j))
        assert commands[name, j] == int(item["n_cmd"]) == 120
        assert int(item["n_queries"]) == 24 and int(item["renders_rechecked"]) == 3
        assert item["end"] == "horizon" and item["strict"] == trial["veto"]
        for field in (*GATES, "touched", "table", "joint_limit", "table_ticks", "seed"):
            assert item[field] == trial[field]
        for field in ("min_mm", "bilateral_s", "hold_s", "peak_mm", "duration_s"):
            assert math.isclose(float(trial[field]), float(item[field]), abs_tol=1e-7)
        assert int(item["limited"]) <= int(item["n_cmd"])
        if item["early_close"]:
            assert bool(int(item["early_close"])) == (float(item["close_distance_tcp_mm"]) > 50)
    assert seen == expected


def position_effect(grid):
    """Response is the fifth requested TCP displacement, before servo limits."""
    summary = defaultdict(list)
    reference = {}
    for item in rows("response"):
        k = item["pose"], item["axis"], item["seed"]
        changes = item["d_front"], item["d_wrist"]
        assert reference.setdefault(k, changes) == changes
        displacement = float(item["d" + item["axis"] + "_mm"])
        assert math.isclose(displacement / 40, float(item["R"]), abs_tol=1e-7)
        summary[item["model"]].append((k, float(item["R"])))
    assert set(summary) == set(grid) - {"geometry"}
    for name, values in sorted(summary.items()):
        assert len({k for k, r in values}) == len(values) == 12
        results = []
        for pose in ("0", "1"):
            for axis in ("x", "y"):
                values_here = [v for k, v in values if k[:2] == (pose, axis)]
                assert len(values_here) == 3
                results.append(round(statistics.mean(values_here), 4))
        print(name, "mean target response (pose 0 x,y and pose 1 x,y):", results)


def paired(grid):
    """Use identical disturbance IDs. The six cell means are the comparison units."""
    for model, base in [("A", "R4C"), ("B", "A"), ("C", "A"), ("C", "B")]:
        if base not in grid or model not in grid:
            continue
        by_cell = defaultdict(list)
        for j, row in grid[model].items():
            ref = grid[base][j]
            assert row["seed"] == ref["seed"] and row["cell"] == ref["cell"]
            by_cell[row["cell"]].append(float(row["min_mm"]) - float(ref["min_mm"]))
        delta = [statistics.mean(by_cell[cell]) for cell in "ABCDEF"]
        assert all(len(a) == 3 for a in by_cell.values())
        print(f"{model} minus {base}, paired closest distance (mm):",
              [round(x, 2) for x in delta], f"mean {statistics.mean(delta):.2f}")


def plot(grid):
    import importlib.util
    import numpy as np
    path = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("study_style", path)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    order = [k for k in ORDER if k in grid]
    names = ["Geom." if k == "geometry" else k for k in order]
    fig, (a, b) = style.plot_pair("Reaching the target and grasping it",
        "M2-037   /   18 paired Bullet scenes per controller   /   six locations with three perturbations each   /   strict scoring")
    series = [("near", "Within 50 mm"), ("both", "Bilateral"), ("pick", "Grasp")]
    colors = ["#679fc0", "#006f68", "#bc5528"]
    for i, (gate, label) in enumerate(series):
        values = [sum(int(r[gate]) for r in grid[name].values()) for name in order]
        bars = a.bar(np.arange(len(order)) + .25 * (i - 1), values, width=.23, label=label, color=colors[i])
        a.bar_label(bars, padding=2, fontsize=8)
    a.set_ylim(0, 20.5)
    a.set_ylabel("Trials")
    a.set_yticks([0, 6, 12, 18])
    a.set_xticks(range(len(order)), names)
    a.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=3, handlelength=1.0, frameon=False, fontsize=9)
    for i, key in enumerate(order):
        distances = [float(grid[key][j]["min_mm"]) for j in range(18)]
        b.scatter(i + np.linspace(-.22, .22, 18), distances, c=style.COLORS[key],
                  edgecolor="white", linewidth=.45, s=22, alpha=.75, zorder=3)
        b.plot([i - .25, i + .25], [statistics.median(distances)] * 2, color=style.INK, lw=2.25, zorder=4)
    b.axhline(50, color="#a0451a", linestyle="--", lw=1.1)
    b.set_xticks(range(len(order)), names)
    b.set_ylim(bottom=0)
    b.set_xlim(-.55, len(order) - .45)
    b.set_title("Closest TCP to ball center (mm)", pad=12, fontsize=11)
    style.save(fig, "paired", "Points show trials. Lines show medians. Geometry receives object positions. Each policy runs for 24 s on its own observations.", ROOT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--plot", action="store_true")
    opts = cli.parse_args()
    trials = compare()
    if len(trials) > 1:
        check_diagnostics(trials)
        position_effect(trials)
        paired(trials)
        if opts.plot:
            plot(trials)
