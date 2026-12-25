"""Separate action amplitude and alignment from an error dominated by quiet joints.

Input contains episode-level validation sums in squared degrees. For every
target and prediction in a window, subtract the same current joint pose.
Each draw resamples complete episodes. A zero target energy has no ratio.
"""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
GROUPS = ("hold", "R4C", "R4F", "A", "B", "C")
FIELDS = ("windows", "components", "truth_sq", "pred_sq", "dot", "error_sq", "abs_sum")


def read_blocks(path):
    totals = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["phase"], row["joints"], row["group"]
            block = row["block"]
            assert block not in totals[key]
            values = np.array([float(row[k]) for k in FIELDS])
            n, size, truth, pred, dot, error, absolute = values
            assert np.isfinite(values).all() and n > 0 and size >= 5 * n
            assert min(truth, pred, error, absolute) >= 0
            assert math.isclose(truth + pred - 2 * dot, error, rel_tol=1e-9, abs_tol=1e-8)
            assert abs(dot) <= math.sqrt(truth * pred) + 1e-7
            assert absolute**2 <= size * error + 1e-6
            totals[key][block] = values
    return totals


def measure(data, rng):
    """Report pooled ratios, plus episode bootstrap intervals when feasible."""
    windows, components, truth, pred, dot, error, absolute = data.sum(axis=0)
    counts = dict(windows=int(windows), episodes=len(data), mean_absolute_deg=absolute / components,
                  human_rms_deg=math.sqrt(truth / components), policy_rms_deg=math.sqrt(pred / components))
    if truth <= 1e-9:
        return counts
    counts.update(projection=dot / truth, amplitude=math.sqrt(pred / truth),
                  squared_gain=1 - error / truth)
    assert math.isclose(counts["squared_gain"], 2 * counts["projection"] - counts["amplitude"]**2,
                        rel_tol=1e-8, abs_tol=1e-9)
    if len(data) >= 5:
        samples = data[rng.integers(0, len(data), (10000, len(data)))].sum(axis=1)
        active = samples[samples[:, 2] > 1e-9]
        gain = 1 - active[:, 5] / active[:, 2]
        lo, hi = np.quantile(gain, [.025, .975])
        counts.update(gain_low=lo, gain_high=hi, usable_resamples=len(gain))
    return counts


def summarize(blocks):
    rows = []
    for phase, joints in sorted({key[:2] for key in blocks}):
        ref = blocks[phase, joints, "hold"]
        keys = sorted(ref)
        draws = np.array([ref[k] for k in keys])
        assert (draws[:, 3:5] == 0).all()
        for group in GROUPS:
            observed = blocks[phase, joints, group]
            assert sorted(observed) == keys
            data = np.array([observed[k] for k in keys])
            assert np.array_equal(draws[:, :3], data[:, :3])
            record = dict(phase=phase, joints=joints, group=group)
            record.update(measure(data, np.random.default_rng(8038)))
            rows.append(record)
    for group in GROUPS:
        samples = [r for r in rows if r["group"] == group and r["joints"] == "combined"
                   and r["phase"] in {"moving", "stationary"}]
        assert sum(r["windows"] for r in samples) == 604
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    results = summarize(read_blocks(ROOT / "motion-blocks.csv"))
    if args.out:
        with args.out.open("w", newline="") as out:
            names = list(dict.fromkeys(k for r in results for k in r))
            writer = csv.DictWriter(out, fieldnames=names, lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)
    print("Moving windows, J1-J6, validation only")
    for r in results:
        if r["phase"] == "moving" and r["joints"] == "combined":
            print(f"{r['group']:4}  projection {r['projection']:+.3f}  "
                  f"amplitude {r['amplitude']:.3f}  gain {r['squared_gain']:+.3f}")


if __name__ == "__main__":
    main()
