"""Separate wrist alignment from the moving jaw in the recorded simulations.

This is the fixed side of the original two-pad projection criterion. It neither
moves the ball nor scores a grasp. Coordinates use millimeters in link 5.
"""
import argparse
from pathlib import Path
import re

import numpy as np

from analysis import ORDER, rows

HZ = 240
FINGERS = 32 | 64
LOWER = np.array([-9.8, -13.0, 82.0])
UPPER = np.array([np.inf, 13.0, 109.0])


def projected_distance(local_mm):
    """Distance to the fixed half-space and the pad's finite lateral bounds."""
    return np.linalg.norm(local_mm - np.clip(local_mm, LOWER, UPPER), axis=-1)


def measure(trace):
    """Use the executed pose and moving sphere at each solver tick."""
    if trace.ndim != 2 or trace.shape[1] != 76 or not np.isfinite(trace).all():
        raise ValueError("Expected the 76 columns of a nominal trajectory.")
    contact = np.flatnonzero(trace[:, 12].astype(int) & FINGERS)
    stop = int(contact[0]) if len(contact) else len(trace)
    if stop == 0:
        raise ValueError("No free approach before contact.")
    rotation = trace[:, 67:76].reshape(-1, 3, 3)
    displacement = 1000 * trace[:, 6:9] - trace[:, 64:67]
    local = np.einsum("ij,ijk->ik", displacement, rotation)
    gap = projected_distance(local)
    # A second expression checks the transform and both finite pad bounds.
    assert np.allclose(np.einsum("ijk,ik->ij", rotation, local), displacement, atol=.001, rtol=0)
    x, y, z = local.T
    inside = (x >= -9.8) & (abs(y) <= 13) & (z >= 82) & (z <= 109)
    assert np.array_equal(inside, gap == 0)
    tick = int(np.argmin(gap[:stop]))
    return dict(
        ticks=len(trace), before_ticks=stop, nearest_tick=tick + 1,
        x_mm=x[tick], y_mm=y[tick], z_mm=z[tick],
        before_mm=gap[tick], all_mm=gap.min(),
        before_inside=int(inside[:stop].sum()), all_inside=int(inside.sum()),
    )


def index(records):
    lookup = {(r["model"], int(r["scene"])): r for r in records}
    assert len(lookup) == len(records) == 108
    assert set(lookup) == {(g, i) for g in ORDER for i in range(18)}
    return lookup


def verify():
    results = index(rows("projection"))
    trials = index([r for r in rows("trials") if r["profile"] == "nominal"])
    aligned = index(rows("alignment"))
    for key, r in results.items():
        trial = trials[key]
        n, end = int(r["ticks"]), int(r["before_ticks"])
        assert 1 <= int(r["nearest_tick"]) <= end <= n
        assert n == round(float(trial["duration_s"]) * HZ)
        assert (end < n) == bool(int(trial["touched"]))
        if end < n:
            assert end + 1 == round(HZ * float(aligned[key]["touch_s"]))
        assert trial["cell"] == aligned[key]["cell"] == r["cell"]
        before, all_ticks = int(r["before_inside"]), int(r["all_inside"])
        assert 0 <= before <= end and 0 <= all_ticks - before <= n - end
        assert int(trial["between"]) <= int(all_ticks > 0)
        pt = np.array([r["x_mm"], r["y_mm"], r["z_mm"]], dtype=float)
        assert abs(projected_distance(pt) - float(r["before_mm"])) < 1e-6
        assert 0 <= float(r["all_mm"]) <= float(r["before_mm"])
        for span in ("before", "all"):
            assert (float(r[span + "_mm"]) == 0) == (int(r[span + "_inside"]) > 0)
    print("Model / fixed side before contact / over full trial / median gap before contact (mm)")
    for model in ORDER:
        group = [results[model, i] for i in range(18)]
        print(model, *(sum(int(r[k]) > 0 for r in group) for k in ("before_inside", "all_inside")),
              round(float(np.median([float(r["before_mm"]) for r in group])), 2))
    fifth = [key for key in results if key[0] in {"A", "B", "C"}]
    for name in ("near", "touched"):
        group = [results[key] for key in fifth if int(trials[key][name])]
        passed = sum(int(r["before_inside"]) > 0 for r in group)
        gap = np.median([float(r["before_mm"]) for r in group])
        print(f"Round five, {name}: {passed}/{len(group)} before contact, median gap {gap:.2f} mm")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, help="Optional nominal NPZ from reproduce.py")
    args = parser.parse_args()
    results = verify()
    if args.trace:
        case = re.fullmatch(r"nominal-(geometry|R4C|R4F|A|B|C)-(\d{2})\.npz", args.trace.name)
        if not case:
            parser.error("Expected nominal-MODEL-NN.npz")
        stored = results[case[1], int(case[2])]
        with np.load(args.trace, allow_pickle=False) as data:
            result = measure(data["a"])
        for name, value in result.items():
            tolerance = .01 if name.endswith("_mm") else 0.
            assert abs(float(stored[name]) - value) <= tolerance, name
        print(args.trace.name, "fixed projection verified")


if __name__ == "__main__":
    main()
