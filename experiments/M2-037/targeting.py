"""Measure which of six stationary centers a recorded approach passed closest to.

This is a descriptive spatial diagnostic. It never moves a ball or scores a
counterfactual pick. Run with --trace on a nominal NPZ from reproduce.py to
recheck one row directly from integrated world transforms.
"""
import argparse
import csv
import importlib.util
import itertools
import json
from pathlib import Path
import re

import numpy as np

from alignment import CELLS, FINGER_BITS, HZ, ORDER, REFERENCE_MM, ROOT, read_table

DISTANCES = tuple(f"to_{cell}_mm" for cell in CELLS)
IDENTITY = np.arange(len(CELLS))
MAPPINGS = np.asarray(list(itertools.permutations(IDENTITY)))
ROW_SWAP = np.array([3, 4, 5, 0, 1, 2])
SIDE_SWAP = np.array([2, 1, 0, 5, 4, 3])


def precontact_length(a):
    """Exclude the entire first tick that logged finger contact with the sphere."""
    if a.ndim != 2 or a.shape[1] != 76 or not np.isfinite(a).all():
        raise ValueError("Expected a finite nominal integration log.")
    finger = np.flatnonzero(a[:, 12].astype(int) & FINGER_BITS)
    return int(finger[0]) if finger.size else len(a)


def distances(a, scene_id, ticks, scenes):
    """Closest 3D approach to each center in the same six-scene block, in mm."""
    block = scene_id // 6
    group = scenes[block * 6 : block * 6 + 6]
    assert [s["cell"] for s in group] == list(CELLS)
    assert all(s["condition"] == block for s in group)
    assert 0 < ticks <= precontact_length(a)
    centers = np.array([s["pt"] for s in group])
    arm = a[:ticks]
    reference = arm[:, 64:67] + arm[:, 67:76].reshape(-1, 3, 3) @ REFERENCE_MM
    return np.linalg.norm(reference[:, None, :] - centers[None, :, :], axis=2).min(axis=0)


def describe(matrix):
    """Rows are observed paths. Columns are target labels within each block."""
    assert matrix.shape == (3, 6, 6)
    assert np.isfinite(matrix).all() and matrix.min() >= 0
    assigned = matrix[:, IDENTITY, IDENTITY]
    others = (matrix.sum(axis=2) - assigned) / 5
    opposite = matrix[:, IDENTITY, ROW_SWAP]
    edge_cells = SIDE_SWAP != IDENTITY
    mirrored = matrix[:, IDENTITY, SIDE_SWAP]
    all_scores = matrix.mean(axis=0)[IDENTITY, MAPPINGS].mean(axis=1)
    assert len(all_scores) == 720 and np.isclose(all_scores[0], assigned.mean())
    assert np.isclose(all_scores.mean(), matrix.mean())
    # A tie is not a unique match. Distances are evaluated in double precision.
    sorted_distances = np.sort(matrix, axis=2)
    unique = (assigned == sorted_distances[:, :, 0]) & (assigned < sorted_distances[:, :, 1])
    return dict(
        n=assigned.size,
        mean_assigned_mm=assigned.mean(),
        mean_other_mm=others.mean(),
        advantage_mm=(others - assigned).mean(),
        row_swap_mm=(opposite - assigned).mean(),
        side_swap_mm=(mirrored - assigned)[:, edge_cells].mean(),
        nearest=int(unique.sum()),
        no_worse_assignments=int(np.sum(all_scores <= all_scores[0] + 1e-9)),
        **{f"advantage_block_{i}_mm": float(x) for i, x in
           enumerate((others - assigned).mean(axis=1))},
    )


def paired_contrast(matrix, targets, permutation):
    """Normalize each difference by that pair's center separation.

    Compare both directions for each pair. An identical path in both directions
    has zero average benefit even when it visits one center much more closely.
    """
    selected = IDENTITY[permutation != IDENTITY]
    switched = permutation[selected]
    assert np.array_equal(permutation[switched], selected)
    separations = np.linalg.norm(targets[:, selected] - targets[:, switched], axis=-1)
    advantage = matrix[:, selected, switched] - matrix[:, selected, selected]
    fractions = advantage / separations
    assert np.all(np.abs(fractions) <= 1 + 1e-9)
    unique = selected < switched
    reverse = np.searchsorted(selected, switched[unique])
    pair_mean = (fractions[:, unique] + fractions[:, reverse]) / 2
    assert np.isclose(pair_mean.mean(), fractions.mean())
    return dict(fraction=fractions.mean(), positive_pairs=int((pair_mean > 1e-9).sum()),
                pairs=pair_mean.size, mean_span_mm=separations.mean())


def summaries(rows, alignment):
    scenes = json.loads((ROOT / "scenes.json").read_text())["trials"]
    centers = np.array([s["pt"] for s in scenes]).reshape(3, 6, 3)
    assert [s["id"] for s in scenes] == list(range(18))
    keys = [(mode, group) for mode in ("precontact", "equal")
            for group in ORDER if mode == "precontact" or group != "geometry"]
    assert len(rows) == 18 * len(keys)
    table = {(r["prefix"], r["model"], int(r["scene"])): r for r in rows}
    assert len(table) == len(rows)
    cap = min(int(table["precontact", g, i]["ticks"])
              for g in ORDER[1:] for i in range(18))
    for mode, group in keys:
        matrix = []
        tick_counts = []
        for i in range(18):
            row = table[mode, group, i]
            assert row["cell"] == CELLS[i % 6]
            ticks = int(row["ticks"])
            tick_counts.append(ticks)
            row_distances = np.array([float(row[k]) for k in DISTANCES])
            if mode == "precontact":
                expected = float(alignment[group, i]["gap_mm"])
                assert abs(expected - row_distances[i % 6]) < 1e-6
            else:
                assert ticks == cap
                full = table["precontact", group, i]
                assert all(value + 1e-8 >= float(full[k]) for k, value in zip(DISTANCES, row_distances))
            matrix.append(row_distances)
        cube = np.array(matrix).reshape(3, 6, 6)
        values = describe(cube)
        for axis, swap in (("row", ROW_SWAP), ("side", SIDE_SWAP)):
            contrast = paired_contrast(cube, centers, swap)
            values.update({axis + "_" + key: value for key, value in contrast.items()})
        yield dict(prefix=mode, model=group, min_ticks=min(tick_counts), max_ticks=max(tick_counts), **values)


def check_response(scenes):
    """Check fixed-noise spatial contrasts and block identities with the scene file."""
    details = read_csv("grid-contrasts.csv")
    summary = read_csv("grid-response.csv")
    assert len(details) == 225 and len(summary) == 10
    assert {(r["model"], r["axis"]) for r in summary} == {
        (g, axis) for g in ORDER[1:] for axis in "xy"}
    for item in summary:
        axis = "xy".index(item["axis"])
        pairs = (("AD", "BE", "CF"), ("AC", "DF"))[axis]
        subset = [d for d in details if d["model"] == item["model"] and d["axis"] == item["axis"]]
        design = set(itertools.product((7451, 7452, 7453), range(3), pairs))
        assert len(design) == len(subset) == int(item["n"])
        assert {(int(r["noise"]), int(r["block"]), r["pair"]) for r in subset} == design
        ratios, spans, outputs = [], [], []
        for row in subset:
            i, j = (6 * int(row["block"]) + CELLS.index(v) for v in row["pair"])
            span = scenes[i]["pt"][axis] - scenes[j]["pt"][axis]
            output = float(row["output_mm"])
            assert span > 0 and np.isclose(span, float(row["target_span_mm"]))
            assert np.isclose(output / span, float(row["ratio"]))
            ratios.append(output / span)
            spans.append(span)
            outputs.append(output)
        for name, value in (("mean", np.mean(ratios)), ("median", np.median(ratios)),
                            ("low", min(ratios)), ("high", max(ratios)),
                            ("positive", sum(v > 0 for v in ratios)),
                            ("span_mm", np.mean(spans)), ("output_mm", np.mean(outputs))):
            assert np.isclose(float(item[name]), value, rtol=0, atol=1e-8)
    print("Verified all 225 initial-state contrasts on the same 18 scenes.")


def read_csv(name):
    with (ROOT / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def plot(results):
    src = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("style", src)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, axes = style.plot_pair(
        "How specific is the path to the assigned target?",
        "M2-037   /   Five learned policies   /   18 paths each   /   Static centers scored along the same executed paths",
        (11.3, 5.65))
    fig.subplots_adjust(left=.095, right=.968, top=.696, bottom=.207, wspace=.30)
    colors = [style.COLORS[g] for g in ORDER[1:]]
    for axis, mode in zip(axes, ("precontact", "equal")):
        items = [r for r in results if r["prefix"] == mode and r["model"] != "geometry"]
        values = [r["advantage_mm"] for r in items]
        axis.axhline(0, color=style.INK, lw=.8)
        axis.bar(ORDER[1:], values, color=colors, width=.59)
        for j, item in enumerate(items):
            blocks = [item[f"advantage_block_{i}_mm"] for i in range(3)]
            axis.scatter(j + np.array([-.14, 0, .14]), blocks, color="white", edgecolors=style.INK,
                         linewidths=1, s=30, zorder=4)
        name = "Before first logged contact" if mode == "precontact" else f'Common first {items[0]["min_ticks"] / HZ:.2f} seconds'
        axis.set_title(name, fontsize=11, pad=12)
        axis.set_ylabel("Other centers minus assigned (mm)")
    low, high = np.array([a.get_ylim() for a in axes]).T
    for axis in axes:
        axis.set_ylim(min(low.min(), 0), max(high.max(), 0))
    style.save(fig, "targeting",
               "Positive values favor the assigned location. Dots show means over six cells in each perturbation block. Noise also varies by scene.",
               ROOT)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trace", action="append", type=Path, default=[])
    cli.add_argument("--plot", action="store_true")
    args = cli.parse_args()
    scenes = json.loads((ROOT / "scenes.json").read_text())["trials"]
    _, alignment = read_table(scenes)
    constant = np.broadcast_to(np.arange(6), (3, 6, 6))
    assert abs(describe(constant)["advantage_mm"]) < 1e-9
    assert describe(constant)["no_worse_assignments"] == 720
    centers = np.array([s["pt"] for s in scenes]).reshape(3, 6, 3)
    for swap in (ROW_SWAP, SIDE_SWAP):
        assert abs(paired_contrast(constant, centers, swap)["fraction"]) < 1e-9
    perfect = np.broadcast_to(1 - np.eye(6), (3, 6, 6))
    assert describe(perfect)["nearest"] == 18 and describe(perfect)["no_worse_assignments"] == 1
    rows = read_csv("target-distances.csv")
    results = list(summaries(rows, alignment))
    recorded = read_csv("targeting.csv")
    assert len(results) == len(recorded)
    for item, raw in zip(results, recorded):
        for k, value in item.items():
            if isinstance(value, str):
                assert value == raw[k]
            else:
                assert np.isclose(value, float(raw[k]), rtol=0, atol=1e-7)
        print(item["prefix"], item["model"], round(item["advantage_mm"], 2), "mm", item["nearest"], "/18")
    for path in args.trace:
        match = re.fullmatch(r"nominal-(geometry|R4C|R4F|A|B|C)-(\d{2})\.npz", path.name)
        if not match:
            raise ValueError("Pass an integrated nominal trace produced by reproduce.py.")
        g, i = match[1], int(match[2])
        chosen = [r for r in rows if (r["model"], int(r["scene"])) == (g, i)]
        assert len(chosen) == (1 if g == "geometry" else 2)
        with np.load(path, allow_pickle=False) as trace:
            for row in chosen:
                n = int(row["ticks"])
                if row["prefix"] == "precontact":
                    assert precontact_length(trace["a"]) == n
                calc = distances(trace["a"], i, n, scenes)
                assert np.allclose(calc, [float(row[k]) for k in DISTANCES], rtol=0, atol=.01)
        print(path.name, "all centers verified")
    check_response(scenes)
    if args.plot:
        plot(results)


if __name__ == "__main__":
    main()
