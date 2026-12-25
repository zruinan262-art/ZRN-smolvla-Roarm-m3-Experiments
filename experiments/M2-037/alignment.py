"""Separate approach errors from ball motion after first contact.

Run from this folder with NumPy. The packaged table contains only synthetic
trials. To check a newly simulated nominal trace, pass its path with --trace.
"""
import argparse
import csv
import importlib.util
import json
from pathlib import Path
import re
import numpy as np

ROOT = Path(__file__).resolve().parent
ORDER = ("geometry", "R4C", "R4F", "A", "B", "C")
CELLS = "ABCDEF"
FINGER_BITS = 32 | 64
HZ = 240
REFERENCE_MM = np.array([12.9, 0.0, 104.0])


def describe(a, scene, model):
    """Use the fixed-link reference before contact, with a frozen target point.

    A log row is an executed state after an integration tick. Columns 64–75
    contain the world translation in mm and a row-major rotation for link 5.
    The point is a diagnostic reference, independent of the moving jaw.
    """
    if a.shape[1] != 76 or not np.isfinite(a).all():
        raise ValueError("Expected a finite 76-column nominal trajectory.")
    touch = np.flatnonzero(a[:, 12].astype(int) & FINGER_BITS)
    end = int(touch[0]) if len(touch) else len(a)
    if end == 0:
        raise ValueError("No approach before first contact.")
    pt = np.asarray(scene["pt"], dtype=float)
    if not np.allclose(a[0, 6:9] * 1000, pt, atol=.01, rtol=0):
        raise ValueError("The ball does not start at the assigned center.")
    rotation = a[:end, 67:76].reshape(-1, 3, 3)
    ref = a[:end, 64:67] + rotation @ REFERENCE_MM
    residual = ref - pt
    k = int(np.argmin(np.linalg.norm(residual, axis=1)))
    x, y, z = residual[k]
    u, v = pt[:2] / np.linalg.norm(pt[:2])
    radial = u * x + v * y
    lateral = -v * x + u * y
    return dict(
        model=model, scene=scene["id"], cell=scene["cell"], seed=scene["seed"],
        touch_s=(end + 1) / HZ if len(touch) else "",
        nearest_s=(k + 1) / HZ, gap_mm=np.linalg.norm(residual[k]),
        x_mm=x, y_mm=y, radial_mm=radial, lateral_mm=lateral, height_mm=z,
        angle_deg=np.degrees(a[k, 5]), table_before=int(np.any(a[:k + 1, 63].astype(int) & 1)),
    )


def read_table(scenes):
    with (ROOT / "alignment.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    grid = {(r["model"], int(r["scene"])): r for r in rows}
    assert len(grid) == len(rows) == len(ORDER) * 18
    for model in ORDER:
        for scene in scenes:
            row = grid[model, scene["id"]]
            assert int(row["seed"]) == scene["seed"] and row["cell"] == scene["cell"]
            if row["touch_s"]:
                assert float(row["nearest_s"]) < float(row["touch_s"])
            gap = float(row["gap_mm"])
            for key in (("x_mm", "y_mm"), ("radial_mm", "lateral_mm")):
                v = [float(row[k]) for k in (*key, "height_mm")]
                assert abs(np.linalg.norm(v) - gap) < 1e-6
    return rows, grid


def plot(rows):
    src = ROOT.parent / "M2-036" / "figures.py"
    spec = importlib.util.spec_from_file_location("portfolio_style", src)
    style = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(style)
    fig, axes = style.plot_pair(
        "Where the approach breaks down",
        "M2-037   /   Before first finger contact   /   Three matched perturbations per cell   /   Median of each quantity",
        (11.3, 6.3))
    fig.subplots_adjust(left=.105, right=.96, bottom=.188, top=.70, wspace=.31)
    configs = [("gap_mm", "Distance to initial ball center (mm)", "Blues"),
               ("angle_deg", "Gripper angle at closest approach (°)", "BuGn")]
    for ax, (key, title, cmap) in zip(axes, configs):
        matrix = np.zeros((len(ORDER), len(CELLS)))
        for i, model in enumerate(ORDER):
            for j, cell in enumerate(CELLS):
                values = [float(r[key]) for r in rows if r["model"] == model and r["cell"] == cell]
                assert len(values) == 3
                matrix[i, j] = np.median(values)
        ax.grid(False)
        vmax = float(np.ceil(matrix.max() / 10) * 10)
        edges = np.arange(7) - 0.5
        ax.pcolormesh(edges, edges, matrix, vmin=0, vmax=vmax, cmap=cmap, shading="flat")
        ax.invert_yaxis()
        for (i, j), value in np.ndenumerate(matrix):
            color = "white" if value > vmax * .63 else "#132e42"
            label = "<0.01" if 0 < value < .01 else f"{value:.1f}"
            ax.text(j, i, label, color=color, fontsize=10, ha="center", va="center")
        ax.set_xticks(range(6), list(CELLS))
        ax.set_yticks(range(6), ["Geom.", *ORDER[1:]])
        ax.tick_params(length=0)
        ax.set_title(title, fontsize=11, pad=12)
        ax.set_xlabel("Far row A–C                         Near row D–F")
    style.save(fig, "alignment",
               "Each run uses the closest fixed-link reference point before contact. Panels have separate color scales starting at zero.", ROOT)


def check_file(path, scenes, grid):
    """Compare one re-integrated trace with the recorded summary."""
    match = re.fullmatch(r"nominal-(geometry|R4C|R4F|A|B|C)-(\d{2})\.npz", path.name)
    if not match:
        raise ValueError("Pass a nominal trace produced by reproduce.py.")
    model, case = match[1], int(match[2])
    with np.load(path, allow_pickle=False) as data:
        result = describe(data["a"], scenes[case], model)
    row = grid[model, case]
    for key, value in result.items():
        if isinstance(value, str):
            assert value == row[key], (path.name, key)
        else:
            tol = .01 if key.endswith("_mm") else .001
            assert abs(float(row[key]) - value) < tol, (path.name, key)
    print(path.name, "alignment verified")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trace", type=Path, action="append", default=[])
    cli.add_argument("--plot", action="store_true")
    args = cli.parse_args()
    scenes = json.loads((ROOT / "scenes.json").read_text())["trials"]
    values, grid = read_table(scenes)
    for model in ORDER:
        sample = [r for r in values if r["model"] == model]
        keys = ["gap_mm", "radial_mm", "lateral_mm", "height_mm", "angle_deg"]
        print(model, {k:round(float(np.median([float(r[k]) for r in sample])), 2) for k in keys})
    for path in args.trace:
        check_file(path, scenes, grid)
    if args.plot:
        plot(values)


if __name__ == "__main__":
    main()
