"""Recalculate the published training ledger and held-out error summaries.

This checks aggregates. Reconstructing camera observations or refitting the
network requires the private dataset and the original model environment.
"""
import csv
import json
import math
import statistics
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text())
AXES = ("anchor_mae", "anchor_j6", "close_open", "still_abs")
PHASES = ("prepare", "approach", "align", "close", "lift", "carry", "release", "withdraw")
METRICS = ("mae_deg", "tcp_mm", "j6_mae_deg", "j6_k5_amplitude_error")


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def close(observed, expected):
    assert math.isclose(float(observed), float(expected), rel_tol=3e-6, abs_tol=1e-7), (observed, expected)


def check_training(name, record, steps, epochs):
    """Check update counts, learning rates, actual gradients and exposure."""
    n = CONFIG["N"]
    width = CONFIG["batch"]
    length = math.ceil(n / width)
    assert length == CONFIG["updates_per_epoch"]
    horizon = CONFIG["epochs"] * length
    assert len(steps) == record["steps"] == (5 if name == "D" else horizon)
    samples = 0
    for i, item in enumerate(steps):
        assert int(item["step"]) == i + 1
        size = min(width, n - (i % length) * width)
        samples += size
        assert int(item["n"]) == size and int(item["samples"]) == samples
        assert int(item["unique"]) == min(n, samples)
        close(item["coverage"], min(1, samples / n))
        close(item["epoch"], samples / n)
        cosine = (1 + math.cos(math.pi * i / horizon)) / 2
        close(item["lr"], CONFIG["eta"] + (CONFIG["lr"] - CONFIG["eta"]) * cosine)
        for key in ("seconds", "grad", "change", "lr"):
            assert 0 < float(item[key]) < math.inf
        assert 0 <= float(item["loss"]) < math.inf
        for key in ("projection_grad", "projection_change"):
            assert (float(item[key]) > 0) == (name == "D")
    assert samples == record["samples"]
    close(record["coverage"], min(1, samples / n))
    close(record["clip_rate"], statistics.mean(float(x["grad"]) > CONFIG["clip"] for x in steps))
    assert len(epochs) == math.ceil(len(steps) / length)
    totals = Counter()
    for i, entry in enumerate(epochs):
        segment = steps[i * length:(i + 1) * length]
        assert int(entry["steps"]) == len(segment)
        count = sum(int(s["n"]) for s in segment)
        assert int(entry["samples"]) == count
        hist = {phase: int(entry[phase]) for phase in PHASES}
        totals.update(hist)
        assert sum(hist.values()) == count
        close(entry["mean_loss"], sum(float(s["loss"]) * int(s["n"]) for s in segment) / count)
        if name != "C" or not i:
            assert int(entry["unique"]) == count
    assert +totals == Counter(record["phase_counts"])
    assert sum(int(s["n"]) for s in steps[record["inherited"]:]) == record["fresh_samples"]


def dominates(first, second):
    pairs = [(float(first[k]), float(second[k])) for k in AXES]
    return all(a <= b for a, b in pairs) and any(a < b for a, b in pairs)


def select(items, record):
    """Find the nondominated validation steps and apply the fixed tie-break."""
    for item in items:
        assert int(item["val_panel_n"]) == 89
        weights = CONFIG["validation_score_weights"]
        close(item["score"], sum(w * float(item[k]) for k, w in zip(AXES, weights)))
        flag = not any(dominates(other, item) for other in items)
        assert flag == (item["nondominated"] == "True")
    best = min((s for s in items if s["nondominated"] == "True"),
               key=lambda r: (float(r["score"]), int(r["step"])))
    assert [r for r in items if r["selected"] == "True"] == [best]
    assert int(best["step"]) == record["step"]
    return float(best["score"]), int(best["step"])


def check_metrics():
    """Cross-check window-weighted, phase-wise and paired episode summaries."""
    scores, blocks = rows("metrics.csv"), rows("blocks.csv")
    bins = {}
    for block in blocks:
        key = block["split"], block["panel"], block["model"]
        group = bins.setdefault(key, {})
        assert block["alias"] not in group
        group[block["alias"]] = block
    for key, group in bins.items():
        split, panel, model = key
        entries = {s["phase"]: s for s in scores if (s["split"], s["panel"], s["model"]) == key}
        main = entries["all"]
        n = sum(int(b["n"]) for b in group.values())
        assert n == int(main["n"]) and len(group) == int(main["episodes"])
        assert n == (89 if panel != "all" else {"validation": 604, "test": 226}[split])
        for metric in METRICS:
            close(main[metric], sum(float(b[metric]) * int(b["n"]) for b in group.values()) / n)
        close(main["macro_mae_deg"], statistics.mean(float(b["mae_deg"]) for b in group.values()))
        for partition in (PHASES, ("stationary", "moving")):
            strata = [entries[phase] for phase in partition if phase in entries]
            assert sum(int(r["n"]) for r in strata) == n
            close(main["mae_deg"], sum(float(r["mae_deg"]) * int(r["n"]) for r in strata) / n)
        for row in entries.values():
            for stem, size in [("j", 6), ("k", 5)]:
                close(row["mae_deg"], statistics.mean(float(row[f"{stem}{i}_mae_deg"]) for i in range(1, size + 1)))
            den = int(row["j6_direction_n"])
            assert 0 <= int(row["j6_correct"]) <= den <= int(row["n"])
            if den:
                close(row["j6_direction"], int(row["j6_correct"]) / den)
    for row in rows("paired.csv"):
        key = (row["split"], row["panel"])
        first, second = (bins[key + (row[k],)] for k in ("first", "second"))
        assert first.keys() == second.keys() and len(first) == int(row["n"])
        metric = row["metric"]
        delta = np.array([float(first[e][metric]) - float(second[e][metric]) for e in sorted(first)])
        close(row["delta"], delta.mean())
        assert int((delta < 0).sum()) == int(row["n_lower"])
        if len(delta) < 5:
            assert not row["lo"] and not row["hi"]
        else:
            draw = np.random.default_rng(8038).choice(delta, size=(10000, len(delta)), replace=True)
            lo, hi = np.quantile(draw.mean(1), [.025, .975])
            close(row["lo"], lo)
            close(row["hi"], hi)
    return len(bins)


def main():
    states = json.loads((ROOT / "checkpoints.json").read_text())
    fit, validation, epochs = rows("training.csv"), rows("selection.csv"), rows("epochs.csv")
    labels = sorted(set(item["group"] for item in fit))
    choices = {}
    for name in labels:
        record = states["groups"][name]
        log = [r for r in fit if r["group"] == name]
        periods = [r for r in epochs if r["group"] == name]
        check_training(name, record, log, periods)
        winner = select([r for r in validation if r["group"] == name], record)
        if name != "D":
            choices[name] = winner
        if record["inherited"]:
            parent = [r for r in fit if r["group"] == record["parent"]]
            for first, second in zip(log[:record["inherited"]], parent):
                assert all(first[k] == second[k] for k in first if k != "group")
    assert min(choices, key=choices.get) == states["selected"]
    assert sum(int(r["suitable5"]) for r in rows("../M2-035/screening.csv")
               if r["split"] == "train") == CONFIG["N"]
    print(f"Validated {len(fit)} update rows, {len(validation)} scored checkpoints and "
          f"{check_metrics()} model/split panels. Validation pick: {states['selected']}.")


if __name__ == "__main__":
    main()
