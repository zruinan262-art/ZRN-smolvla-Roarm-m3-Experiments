"""Run real SmolVLA on a static simulated scene and record gate decisions."""
import json
import os
import resource
import time

import numpy as np
from PIL import Image, ImageDraw

from offline import BACKBONE, DATA, MODEL, OUT, ROOT
from sim_adapter import ActionAdapter, FEATURES, joint_audit, observation
from sim_camera import CAMERAS, render

TASK = "Pick up the candy and put it in the box"
LABEL = "SYNTHETIC_RENDERED_RGB / STATIC_NO_ACTUATION"


def main():
    import torch
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lerobot.policies.factory import make_pre_post_processors
    from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
    from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy

    out = ROOT / "outputs/SMOL-FAST-TRACK-002"
    out.mkdir(exist_ok=False)
    rows = joint_audit()
    info = json.loads((DATA / "meta/info.json").read_text())
    for key in ("observation.state", "action"):
        if tuple(info["features"][key]["names"]) != FEATURES:
            raise ValueError(f"Unexpected dataset fields for {key}")

    front, wrist = (render(camera) for camera in CAMERAS)
    grid = Image.new("RGB", (1280, 1016), (28, 28, 28))
    draw = ImageDraw.Draw(grid)
    for column, (camera, frame) in enumerate(zip(CAMERAS, (front, wrist), strict=True)):
        x = column * 640
        frame.save(out / f"synthetic-{camera}.png")
        for y, label, img in [(0, "Training demonstration", Image.open(OUT / f"frame-0000-{camera}.png")),
                              (508, "Static simulator", frame)]:
            draw.text((x + 10, y + 6), f"{label} / {camera}", fill="white")
            grid.paste(img, (x, y + 28))
    grid.save(out / "camera-comparison.png")

    torch.set_num_threads(min(6, len(os.sched_getaffinity(0))))
    torch.manual_seed(20261209)
    start = time.monotonic()
    config = SmolVLAConfig.from_pretrained(str(MODEL), local_files_only=True)
    config.device = "cpu"
    config.vlm_model_name = str(BACKBONE)
    config.load_vlm_weights = False
    policy = SmolVLAPolicy.from_pretrained(str(MODEL), config=config, local_files_only=True, strict=True).eval()
    pre, post = make_pre_post_processors(config, str(MODEL), preprocessor_overrides={
        "device_processor": {"device": "cpu"},
        "tokenizer_processor": {"tokenizer_name": str(MODEL / "tokenizer")},
    })
    load_s = time.monotonic() - start

    gate = ActionAdapter()
    # Numerical fixture only. No verified conversion ties this vector to the rendered arm.
    state = np.array([0, 0, 1.5708, 0, 0, 0], dtype=np.float32)
    steps = []
    for tick in range(2):
        snapshot = time.monotonic_ns()
        batch = observation((snapshot, front), (snapshot, wrist), (snapshot, state), TASK)
        batch = {name: torch.from_numpy(value) if isinstance(value, np.ndarray) else value
                 for name, value in batch.items()}
        policy.reset()
        start = time.monotonic()
        with torch.inference_mode():
            raw = policy.predict_action_chunk(pre(batch))
            processed = post(raw)
        elapsed = time.monotonic() - start
        raw = raw.cpu().numpy()
        processed = processed.cpu().numpy()
        if raw.shape != (1, 50, 6) or not np.isfinite(raw).all():
            raise ValueError("Invalid model output")
        rejection = gate.screen(processed, gate.epoch, elapsed, 30.0)
        if rejection not in ("MAPPING_NOT_VERIFIED", "DEADLINE_EXCEEDED"):
            raise ValueError(rejection)
        steps.append({"tick": tick, "snapshot_monotonic_ns": snapshot, "inference_s": elapsed,
                      "raw_shape": list(raw.shape), "raw": raw.tolist(), "processed": processed.tolist(),
                      "processed_finite": bool(np.isfinite(processed).all()),
                      "decision": rejection, "executed": False})
        print(f"step {tick}: {elapsed:.3f}s / {rejection}", flush=True)
    fig, axes = plt.subplots(3, 2, figsize=(10, 7), sharex=True)
    for j, ax in enumerate(axes.flat):
        for step in steps:
            ax.plot(np.asarray(step["processed"])[0, :, j], label=f"Tick {step['tick']}")
        ax.set_title(FEATURES[j])
        ax.grid(alpha=.3)
    axes[0, 0].legend()
    fig.supxlabel("Predicted action index (no execution)")
    fig.supylabel("Dataset action scale (units unverified)")
    fig.tight_layout()
    fig.savefig(out / "unexecuted-action-curves.png", dpi=150)
    (out / "preview.json").write_text(json.dumps({
        "label": LABEL, "task": TASK, "steps": steps, "model_load_s": load_s,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "camera_config": CAMERAS, "frame_format": "RGB uint8 HWC 480×640×3",
        "state_fixture": state.tolist(), "state_semantics": "SYNTHETIC_VECTOR_NOT_CALIBRATED",
        "joint_candidates": rows, "dataset_physical_mapping": "NOT_VERIFIED",
        "diagnostic_deadline_s": 30.0, "controller_commands": 0,
    }, ensure_ascii=False, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
