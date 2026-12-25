"""Offline operations for a five-action chunk. All angles are in radians.

Batch N has current state (N, 6) and a future feedback block (N, 5, 6).
The observed state is repeated as the reference for every target displacement.
There is no cumulative sum, motion interface or action adapter.
"""
import json
from pathlib import Path

import numpy as np

EPS = 1.e-8
ROOT = Path(__file__).resolve().parent


def block(state, actions):
    q = np.asarray(state, dtype=np.float32)
    a = np.asarray(actions, dtype=np.float32)
    if q.ndim != 2 or q.shape[1] != 6 or a.shape != (len(q), 5, 6):
        raise ValueError("Expected an N by 6 state and an N by 5 by 6 action chunk")
    if not len(q) or not (np.isfinite(q).all() and np.isfinite(a).all()):
        raise ValueError("Use finite, nonempty feedback windows")
    return q[:, None, :], a


def action_targets(state, feedback, kind):
    current, future = block(state, feedback)
    if kind == "absolute":
        return future.copy()
    if kind == "delta":
        return future - current
    raise ValueError("Use absolute or delta")


def training_statistics(state, feedback, kind):
    """Call on training windows only. Each occurrence of a target has one vote."""
    chunks = action_targets(state, feedback, kind).reshape(-1, 6)
    arrays = {"observation.state": np.asarray(state, np.float32), "action": chunks}
    return {k: {"mean": x.mean(axis=0).tolist(), "std": x.std(axis=0).tolist()}
            for k, x in arrays.items()}


def bias_scale(stats):
    mean, std = [np.asarray(stats["action"][k], dtype=np.float32) for k in ("mean", "std")]
    if mean.shape != (6,) or std.shape != (6,) or not np.isfinite([mean, std]).all() or np.any(std <= 0):
        raise ValueError("Need six finite means and six positive training standard deviations")
    return mean, std + EPS


def encode(state, feedback, kind, stats):
    mean, scale = bias_scale(stats)
    return (action_targets(state, feedback, kind) - mean) / scale


def decode(state, standardized, kind, stats):
    """Decode standardized model output once. The result contains absolute targets."""
    mean, scale = bias_scale(stats)
    current, generated = block(state, standardized)
    actions = generated * scale + mean
    if kind == "absolute":
        return actions
    if kind == "delta":
        return current + actions
    raise ValueError("Use absolute or delta")


def training_order(phase, epoch, arm, cfg):
    """Zero-based epoch. C changes sampling from epoch one onward."""
    phase = np.asarray(phase)
    if len(phase) != cfg["N"] or epoch not in range(cfg["epochs"]):
        raise ValueError("Check the window count and zero-based epoch")
    rng = np.random.default_rng(cfg["seed"] + epoch)
    if arm == "C" and epoch > 0:
        weights = np.array([cfg["extra_weight"].get(p, 1) for p in phase], dtype=float)
        return rng.choice(len(phase), len(phase), replace=True, p=weights / weights.sum())
    if arm not in "ABCD" or len(arm) != 1:
        raise ValueError("Unknown experimental group")
    return rng.permutation(len(phase))


def self_test():
    """Boundary cases only. This is a transform test, not an experimental result."""
    stats = json.loads((ROOT / "scales.json").read_text())
    q = np.arange(6, dtype=np.float32)[None] * .12
    future = np.repeat(q[:, None], 5, axis=1)
    for sign in (0, -1, 1):
        target = future + sign * np.arange(1, 6, dtype=np.float32)[None, :, None] * .05
        for kind in ("absolute", "delta"):
            y = encode(q, target, kind, stats[kind])
            recovered = decode(q, y, kind, stats[kind])
            np.testing.assert_allclose(recovered, target, atol=1.e-6, rtol=0)
            if sign:
                assert np.sign(recovered[0, -1, 5] - q[0, 5]) == sign
    for invalid in [np.zeros((1, 4, 6)), np.full((1, 5, 6), np.nan)]:
        try:
            action_targets(q, invalid, "delta")
        except ValueError:
            continue
        raise AssertionError("Invalid block accepted")
    print("Reconstruction, signs, zero displacement and invalid-window tests passed.")


if __name__ == "__main__":
    self_test()
