"""Where did raw policy targets exceed the bounds in the archived scorer?

All policy targets are pre-limiter values in radians from synthetic rollouts.
Each slot counts once in the any-axis metric, even if two axes exceeded limits.
No real robot, model or simulation engine is required to inspect these inputs.
"""
import argparse
import csv
from pathlib import Path
import sys
from collections import defaultdict

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "examples/minimal_physics_grasp"))
from evaluate import HIGH, LOW, outside

TOL = 1e-6  # The existing evaluator's floating-point allowance in radians.
HZ = 5


def read(name):
    with (HERE / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def align():
    """Reconcile pre-limiter targets, event counts and evaluator vetoes."""
    control = defaultdict(dict)
    for row in read("simulated_commands.csv"):
        key = row["model"], int(row["scene"])
        idx = int(row["index"])
        assert idx not in control[key]
        control[key][idx] = [float(row[f"J{i}"]) for i in range(1, 7)]
    diagnostics = {(r["model"], int(r["scene"])): r for r in read("diagnostics.csv")}
    assert set(diagnostics) == set(control)
    result = defaultdict(list)
    for key in sorted(control):
        observations = control[key]
        trial = diagnostics[key]
        assert sorted(observations) == list(range(int(trial["n_cmd"])))
        assert len(observations) == 24 * HZ
        angles = np.asarray([observations[j] for j in range(len(observations))])
        assert np.isfinite(angles).all()
        lower = angles < LOW - TOL
        upper = angles > HIGH + TOL
        mask = lower | upper
        assert bool(mask.any()) == bool(outside(angles)) == ("raw_limit" in trial["strict"].split("|"))
        assert int(mask.any(1).sum()) == int(trial["angle_clip"])
        result[key[0]].append(angles)
    return result


def statistics():
    records = []
    for model, sample in align().items():
        q = np.stack(sample)
        assert q.shape == (18, 120, 6)
        for j in range(6):
            angle = q[:, :, j]
            below = angle < LOW[j] - TOL
            above = angle > HIGH[j] + TOL
            exceeds = below | above
            active = exceeds.any(axis=1)
            onset = np.argmax(exceeds[active], axis=1) / HZ
            excess = np.maximum(LOW[j] - angle, angle - HIGH[j])[exceeds]
            records.append(dict(
                model=model, joint=f"J{j+1}", trials=len(q), targets=angle.size,
                affected_trials=int(active.sum()), below_count=int(below.sum()), above_count=int(above.sum()),
                first_five=int(exceeds[:, :5].sum()),
                first_s_median=float(np.median(onset)) if onset.size else None,
                median_excess_deg=float(np.rad2deg(np.median(excess))) if excess.size else None,
                peak_excess_deg=float(np.rad2deg(excess.max())) if excess.size else None,
            ))
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = statistics()
    if args.out:
        with args.out.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, list(data[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    for item in data:
        if item["affected_trials"]:
            print(item["model"], item["joint"], "trials", item["affected_trials"],
                  "below/above", item["below_count"], item["above_count"])
