"""Reintegrate saved simulated targets while varying one plant parameter.

The original controller never observes the alternate plant. These are
fixed-target sensitivity checks, not independent closed-loop policy trials.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from reproduce import EXAMPLE, HERE, MESHES, PROFILES, check, np, simulate, solver_context


def summarize(trace, hz):
    """Return normal-force magnitudes and guard counts at the actual sample rate."""
    a = trace["a"]
    assert a.shape == (24 * hz, 76)
    targets = np.asarray(trace["raw"], dtype="<f8")
    assert targets.shape == (120, 6)
    force = a[:, 36] + a[:, 38]
    guard = a[:, 63].astype(int) & 1
    active = force > 0.001
    strike = int(force.argmax()) if active.any() else None
    return {
        "targets_sha256": hashlib.sha256(targets.tobytes()).hexdigest(),
        "fixed_peak_N": a[:, 36].max(), "moving_peak_N": a[:, 38].max(),
        "sum_peak_N": force.max(), "peak_index": strike,
        "peak_load_Nm": abs(a[:, 58]).max(),
        "normal_impulse_Ns": force.sum() / hz,
        "contact_s": active.sum() / hz,
        "guard_ticks": int(guard.sum()), "guard_s": guard.sum() / hz,
        "max_ball_shift_mm": np.linalg.norm(a[:, 6:8] - a[0, 6:8], axis=1).max() * 1000,
    }


def compare(config, scenes, case, model, trace_dir):
    """Reproduce nominal scoring first. A mismatch invalidates the comparison."""
    fingerprint = None
    for profile, (height, friction, hz) in PROFILES.items():
        details = {}

        def record(trace, rate):
            details.update(summarize(trace, rate))

        result = simulate(config, scenes, case, profile, model, trace_dir, inspect=record)
        if profile == "nominal":
            differences = check(result, case, profile, model)
            if differences:
                raise ValueError(f"Nominal replay mismatch in {model} {case} {differences}")
            fingerprint = details["targets_sha256"]
        if details["targets_sha256"] != fingerprint:
            raise ValueError("Inconsistent commands across profiles")
        yield {
            "model": model, "scene": case, "cell": scenes["trials"][case]["cell"],
            "profile": profile, "height_mm": height, "friction": friction, "hz": hz,
            **details,
            **{k: int(result[k]) for k in (
                "near", "touched", "both", "stable", "lift", "physical_grasp",
                "pick", "placed", "table")},
            **{k: result[k] for k in (
                "depth_mm", "min_mm", "peak_mm", "bilateral_s", "hold_s", "veto")},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("R4C", "R4F", "A", "B", "C"), default="C")
    parser.add_argument("--case", type=int, choices=range(18), default=4)
    parser.add_argument("--all", action="store_true", help="Use all 18 scenes")
    parser.add_argument("--out", required=True, type=Path, help="New CSV path")
    parser.add_argument("--traces", type=Path, help="Optional new trace directory")
    parser.add_argument("--include", type=Path, default=Path("/usr/include/bullet"))
    parser.add_argument("--meshes", type=Path, default=MESHES)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new CSV path")
    if args.traces:
        args.traces.mkdir(parents=True, exist_ok=False)
    config = json.loads((EXAMPLE / "config.json").read_text())
    scenes = json.loads((HERE / "scenes.json").read_text())
    rows = []
    with solver_context(config, args.meshes, args.include):
        for case in range(18) if args.all else [args.case]:
            results = list(compare(config, scenes, case, args.model, args.traces))
            print(args.model, case, "peak N", [round(r["sum_peak_N"], 3) for r in results],
                  flush=True)
            rows.extend(results)
    with args.out.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
