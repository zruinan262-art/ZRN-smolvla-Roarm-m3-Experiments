"""Full-corpus, non-actuating diagnostics for the pinned training dataset."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyarrow.parquet as pq
from safetensors.numpy import load_file

from offline import DATA, MODEL, ROOT
from sim_adapter import FEATURES, joint_audit

PERCENTILES = [0, 1, 5, 25, 50, 75, 95, 99, 100]


def summary(values):
    return {
        "count": len(values), "min": values.min(axis=0).tolist(), "max": values.max(axis=0).tolist(),
        "mean": values.mean(axis=0).tolist(), "std_population": values.std(axis=0).tolist(),
        "percentiles": dict(zip(map(str, PERCENTILES), np.percentile(values, PERCENTILES, axis=0).tolist())),
    }


def check_limits(values, limits):
    lower = values < limits[:, 0]
    upper = values > limits[:, 1]
    return {"lower_per_joint": lower.sum(axis=0).tolist(), "upper_per_joint": upper.sum(axis=0).tolist(),
            "frames_any": int(np.any(lower | upper, axis=1).sum())}


def plot_grid(out, filename, xlabel, draw):
    fig, axes = plt.subplots(3, 2, figsize=(12, 8))
    for joint, ax in enumerate(axes.flat):
        draw(ax, joint)
        ax.set_title(FEATURES[joint])
        ax.grid(alpha=.2)
    axes.flat[0].legend()
    fig.supxlabel(xlabel)
    fig.tight_layout()
    fig.savefig(out / filename, dpi=150)
    plt.close(fig)


def main():
    out = ROOT / "outputs/SMOL-005-RECOVERY-001"
    out.mkdir(exist_ok=False)
    table = pq.read_table(DATA / "data/chunk-000/file-000.parquet",
                          columns=["episode_index", "frame_index", "timestamp", "observation.state", "action"])
    episode = table["episode_index"].to_numpy()
    frame = table["frame_index"].to_numpy()
    times = table["timestamp"].to_numpy()
    changes = episode[1:] == episode[:-1]
    starts = np.flatnonzero(np.r_[True, ~changes])
    ends = np.r_[starts[1:] - 1, len(episode) - 1]
    if (len(episode) != 27418 or len(starts) != 72 or
            len(np.unique(episode)) != len(starts) or not np.all(frame[starts] == 0) or
            not np.all(np.diff(frame)[changes] == 1) or not np.all(np.diff(times)[changes] > 0)):
        raise ValueError("Unexpected episode boundaries or ordering")
    state, action = (np.array(table[key].to_pylist(), dtype=np.float64)
                     for key in ("observation.state", "action"))
    if state.shape != (27418, 6) or action.shape != state.shape or not np.isfinite([state, action]).all():
        raise ValueError("Non-finite or invalid data")
    stats = load_file(str(MODEL / "policy_preprocessor_step_5_normalizer_processor.safetensors"))
    post = load_file(str(MODEL / "policy_postprocessor_step_0_unnormalizer_processor.safetensors"))
    def normalize(values, key):
        return (values - stats[key + ".mean"]) / (stats[key + ".std"].astype(np.float64) + 1e-8)

    raw = {"state": state, "action": action}
    normalized = {"state": normalize(state, "observation.state"), "action": normalize(action, "action")}
    limits = np.array([item["limits_rad"] for item in joint_audit()])
    hypotheses = {"identity_radians": {k: check_limits(v, limits) for k, v in raw.items()},
                  "degrees_to_radians": {k: check_limits(np.deg2rad(v), limits) for k, v in raw.items()}}
    pred = json.loads((ROOT / "outputs/SMOL-FAST-TRACK-001/cpu-inference.json").read_text())
    chunks = {k: np.concatenate([np.asarray(s[key])[0] for s in pred["samples"]])
              for k, key in [("raw_normalized", "raw"), ("postprocessed_dataset_scale", "postprocessed")]}
    delta = np.diff(action, axis=0)[changes]
    def correlation(x, y):
        return [float(np.corrcoef(a, b)[0, 1]) for a, b in zip(x.T, y.T, strict=True)]

    result = {
        "dataset": str(DATA), "episodes": len(starts), "frames": len(episode), "feature_order": FEATURES,
        "physical_units": "NOT_VERIFIED", "raw_dataset": {k: summary(v) for k, v in raw.items()},
        "adjacent_action_delta": summary(delta), "adjacent_action_abs_delta": summary(np.abs(delta)),
        "action_minus_state_same_timestamp": summary(action - state),
        "state_action_pearson_same_timestamp": correlation(state, action),
        "action_to_next_state_pearson": correlation(action[:-1][changes], state[1:][changes]),
        "start": {k: summary(v[starts]) for k, v in raw.items()},
        "end": {k: summary(v[ends]) for k, v in raw.items()},
        "normalized_dataset": {k: summary(v) for k, v in normalized.items()},
        "checkpoint_action_stats_match": all(np.array_equal(stats["action." + k], post["action." + k])
                                             for k in ("mean", "std")),
        "prior_model_samples": {k: summary(v) for k, v in chunks.items()},
        "static_hypotheses_rejected_for_deployment": hypotheses, "controller_commands": 0,
        "episode_endpoints": [{"episode": int(episode[i]), "frames": int(j-i+1),
                               "first_state": state[i].tolist(), "last_state": state[j].tolist(),
                               "first_action": action[i].tolist(), "last_action": action[j].tolist()}
                              for i, j in zip(starts, ends, strict=True)],
    }
    (out / "dataset-statistics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")

    def hist(ax, j):
        limits_j = np.linspace(min(state[:,j].min(), action[:,j].min()),
                               max(state[:,j].max(), action[:,j].max()), 61)
        for key, values in raw.items():
            ax.hist(values[:, j], bins=limits_j, histtype="step", label=key)
    plot_grid(out, "raw-distributions.png", "Raw dataset value (unit unverified)", hist)

    def plot_ends(ax, j):
        ax.scatter(state[starts,j], state[ends,j], s=10, alpha=.65, label="State")
        ax.scatter(action[starts,j], action[ends,j], s=10, alpha=.55, label="Action")
        ax.set_ylabel("Final value")
    plot_grid(out, "episode-endpoints.png", "Initial value (unit unverified)", plot_ends)

    chosen = int(np.argmin(np.abs((ends-starts+1) - np.median(ends-starts+1))))
    for selection, tag in [(0, "000"), (chosen, f"{episode[starts[chosen]]:03}")]:
        segment = slice(starts[selection], ends[selection]+1)
        def sequence(ax, j):
            for key, values in raw.items():
                ax.plot(times[segment], values[segment, j], label=key)
        plot_grid(out, f"episode-{tag}-time-series.png", "Episode time (s)", sequence)

    def plot_delta(ax, j):
        ax.hist(delta[:,j], bins=101, histtype="step", label="Action delta")
        ax.set_yscale("log")
    plot_grid(out, "action-deltas.png", "One-frame difference, within each episode", plot_delta)
    print("episode counts", len(starts), len(episode), "hypotheses", hypotheses)


if __name__ == "__main__":
    main()
