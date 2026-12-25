"""Reference sampler for the round-five experiment.

Labels belong to the *training windows*, in their source order. Frame-level
information from validation and test episodes must never be passed here.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

SETTINGS = json.loads(Path(__file__).with_name("config.json").read_text())
ALLOWED = {"prepare", "approach", "align", "close", "lift", "carry", "release", "withdraw"}


def epoch_order(labels, epoch, group, config=SETTINGS):
    """Return zero-based window indices in draw order for a one-based epoch."""
    if not len(labels) or not set(labels) <= ALLOWED:
        raise ValueError("Use at least one valid training phase label")
    if epoch not in range(1, config["epochs"] + 1) or group not in {"A", "B", "C", "D"}:
        raise ValueError("Group or epoch outside the registered schedule")
    if group == "D" and epoch != 1:
        raise ValueError("The visual feasibility check only uses five updates")
    n = len(labels)
    rng = np.random.default_rng(config["seed"] + epoch - 1)
    if group == "C" and epoch > 1:
        weights = np.array([config["extra_weight"].get(label, 1) for label in labels], float)
        return rng.choice(n, size=n, replace=True, p=weights / weights.sum())
    order = rng.permutation(n)
    return order[:5 * config["batch"]] if group == "D" else order


def batches(labels, group, config=SETTINGS):
    """Yield an update at a time, keeping the short final batch of each pass."""
    batch = config["batch"]
    for epoch in range(1, 2 if group == "D" else config["epochs"] + 1):
        order = epoch_order(labels, epoch, group, config)
        for i in range(0, len(order), batch):
            yield order[i:i + batch].tolist()


def fingerprint(draws):
    """Order digest, including batch boundaries and the last partial batch."""
    raw = json.dumps(list(draws), separators=(",", ":")).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def verify():
    # The label-independent shuffle is reproducible from N alone. Matching
    # C after epoch one also requires the withheld training phase sequence.
    for group, epoch in [("unknown", 1), ("C", 0), ("D", 3)]:
        try:
            epoch_order(["close"], epoch, group)
            raise AssertionError("Invalid request was not rejected")
        except ValueError:
            pass
    labels = ["prepare"] * SETTINGS["N"]
    first = epoch_order(labels, 1, "A")
    assert np.array_equal(first, epoch_order(labels, 1, "C"))
    assert np.array_equal(first[:20], epoch_order(labels, 1, "D"))
    full = list(batches(labels, "A"))
    assert len(full) == SETTINGS["epochs"] * SETTINGS["updates_per_epoch"]
    assert full == list(batches(labels, "B"))
    if Path(__file__).with_name("checkpoints.json").is_file():
        records = json.loads(Path(__file__).with_name("checkpoints.json").read_text())["groups"]
        for group in ("A", "B", "D"):
            if group in records:
                assert fingerprint(batches(labels, group)) == records[group]["draws_sha256"]
    print("Matched shuffles, tail batches and sampled-index checks passed.")


if __name__ == "__main__":
    verify()
