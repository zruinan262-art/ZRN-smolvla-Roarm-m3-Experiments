"""Evaluate the pinned SmolVLA checkpoint with paired recorded observations."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import subprocess
import time

import av
import numpy as np
from PIL import Image
import pyarrow.parquet as pq

ROOT = Path("/mnt/f/VLA_Resources/SmolVLA")
OUT = ROOT / "outputs" / "SMOL-FAST-TRACK-001"
DATA = ROOT / "datasets/roarm_m3_candy_pick_place/b0f360f313dec836d91c4cdc6e825f6b14c29891"
MODEL = ROOT / "models/smolvla_roarm_m3_candy_pick_place/e5c7ba30120e9607d23d64481b8ee7eee8fcf43a"
BACKBONE = ROOT / "models/SmolVLM2-500M-Video-Instruct/4cde9d208e19519c36917aa170fffc7e381aa0ad"
CAMERAS = ["front", "wrist"]
FPS = 20


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def extract():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    info = json.loads((DATA / "meta/info.json").read_text())
    table = pq.read_table(DATA / "data/chunk-000/file-000.parquet")
    episodes = pq.read_table(DATA / "meta/episodes/chunk-000/file-000.parquet").to_pylist()
    tasks = pq.read_table(DATA / "meta/tasks.parquet").to_pylist()
    assert len(table) == info["total_frames"] and len(episodes) == info["total_episodes"]
    episode = next(row for row in episodes if row["episode_index"] == 0)
    subset = table.slice(episode["dataset_from_index"], episode["length"]).to_pylist()
    assert all(row["episode_index"] == 0 and row["frame_index"] == i for i, row in enumerate(subset))
    times = np.array([row["timestamp"] for row in subset])
    assert np.max(np.abs(times - np.arange(len(subset)) / FPS)) < 0.001
    indices = [0, (len(subset) - 50) // 2, len(subset) - 50]
    assert len(set(indices)) == 3 and min(indices) >= 0
    states = np.asarray([row["observation.state"] for row in subset])
    actions = np.asarray([row["action"] for row in subset])
    assert states.shape == actions.shape == (len(subset), 6)
    assert np.isfinite(states).all() and np.isfinite(actions).all()
    pts = {i: {} for i in indices}
    inputs = []
    for camera in CAMERAS:
        prefix = f"videos/observation.images.{camera}"
        offset = episode[prefix + "/from_timestamp"]
        end = episode[prefix + "/to_timestamp"]
        assert abs(end - offset - len(subset) / FPS) < 0.05
        chunk, file_idx = episode[prefix + "/chunk_index"], episode[prefix + "/file_index"]
        path = DATA / info["video_path"].format(video_key=f"observation.images.{camera}",
                                               chunk_index=chunk, file_index=file_idx)
        inputs += ["-ss", str(offset), "-i", str(path)]
        wanted = {round((offset + times[i]) * FPS): i for i in indices}
        with av.open(str(path)) as container:
            for frame in container.decode(video=0):
                ts = float(frame.pts * frame.time_base)
                i = wanted.get(round(ts * FPS))
                if i is not None and camera not in pts[i]:
                    error = abs(ts - offset - times[i])
                    assert error < 0.025
                    assert (frame.height, frame.width) == (480, 640)
                    Image.fromarray(frame.to_ndarray(format="rgb24")).save(OUT / f"frame-{i:04d}-{camera}.png")
                    pts[i][camera] = {"video_pts_s": ts, "episode_offset_s": offset, "delta_s": error}
                if all(camera in row for row in pts.values()):
                    break
        assert all(camera in row for row in pts.values())
    video = OUT / "episode-000-demonstration-front-wrist.mp4"
    if not video.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-n", *inputs, "-filter_complex",
                        "[0:v][1:v]hstack=inputs=2:shortest=1", "-frames:v", str(len(subset)),
                        "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)], check=True)
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                     "-show_entries", "stream=nb_frames", "-of",
                                     "default=nw=1:nk=1", str(video)], text=True)
    if int(probe) != len(subset):
        raise ValueError(f"Unexpected frame count in {video}: {probe.strip()}")
    find_task = lambda row: next(t for t in tasks if t["task_index"] == row["task_index"])
    samples = []
    for i in indices:
        row = subset[i]
        task_row = find_task(row)
        task = next(value for value in task_row.values() if isinstance(value, str))
        samples.append({"frame_index": i, "timestamp_s": row["timestamp"], "task": task,
                        "state": row["observation.state"], "reference_action": row["action"],
                        "synchronization": pts[i], "reference_chunk": actions[i:i + 50].tolist()})
    save("dataset-observations.json", {"dataset": info, "actual_rows": len(table),
         "episode_frames": len(subset), "episode_index": 0, "samples": samples,
         "max_table_time_delta_s": float(np.max(np.abs(times - np.arange(len(subset)) / FPS))),
         "units": "NOT_VERIFIED"})
    fig, axes = plt.subplots(3, 2, figsize=(11, 7), sharex=True)
    for j, ax in enumerate(axes.flat):
        ax.plot(times, states[:, j], label="State")
        ax.plot(times, actions[:, j], label="Demonstrator action")
        ax.set_title(info["features"]["action"]["names"][j])
        ax.grid(alpha=.3)
    axes.flat[0].legend()
    fig.supxlabel("Episode time (s)")
    fig.supylabel("Recorded value (unit not verified)")
    fig.tight_layout()
    fig.savefig(OUT / "episode-000-state-action.png", dpi=150)
    plt.close(fig)


def predict():
    import torch
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lerobot.policies.factory import make_pre_post_processors
    from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
    from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
    from safetensors.torch import load_file

    torch.set_num_threads(min(6, len(os.sched_getaffinity(0))))
    torch.manual_seed(20261208)
    before = time.perf_counter()
    config = SmolVLAConfig.from_pretrained(str(MODEL), local_files_only=True)
    config.device = "cpu"
    config.vlm_model_name = str(BACKBONE)
    # All parameters must come from the fine-tuned snapshot. Load strict below.
    config.load_vlm_weights = False
    policy = SmolVLAPolicy.from_pretrained(str(MODEL), config=config, local_files_only=True, strict=True).eval()
    pre, post = make_pre_post_processors(config, str(MODEL), preprocessor_overrides={
        "device_processor": {"device": "cpu"},
        "tokenizer_processor": {"tokenizer_name": str(MODEL / "tokenizer")},
    })
    load_seconds = time.perf_counter() - before
    print("strict CPU load OK", load_seconds, flush=True)
    inputs = json.loads((OUT / "dataset-observations.json").read_text())
    values = []
    processed_stats = {}
    for name in ["policy_preprocessor_step_5_normalizer_processor.safetensors",
                 "policy_postprocessor_step_0_unnormalizer_processor.safetensors"]:
        processed_stats[name] = {key: t.tolist() for key, t in load_file(str(MODEL / name)).items()}
    save("checkpoint-normalization.json", processed_stats)
    for sample in inputs["samples"]:
        i = sample["frame_index"]
        data = {"task": sample["task"], "observation.state": torch.tensor(sample["state"], dtype=torch.float32)}
        for camera in CAMERAS:
            pixels = np.array(Image.open(OUT / f"frame-{i:04d}-{camera}.png").convert("RGB"))
            data[f"observation.images.{camera}"] = torch.from_numpy(pixels).permute(2, 0, 1).float() / 255
        policy.reset()
        began = time.perf_counter()
        with torch.inference_mode():
            raw = policy.predict_action_chunk(pre(data))
            processed = post(raw)
        elapsed = time.perf_counter() - began
        assert tuple(raw.shape) == tuple(processed.shape) == (1, 50, 6)
        assert torch.isfinite(raw).all() and torch.isfinite(processed).all()
        reference = np.array(sample["reference_chunk"])
        array = processed[0].cpu().numpy()
        error = array - reference
        values.append({**sample, "raw_shape": list(raw.shape), "raw": raw.tolist(),
              "postprocessed": processed.tolist(), "inference_with_processors_seconds": elapsed,
              "nan_or_inf": False, "mae": np.abs(error).mean(axis=0).tolist(),
              "rmse": np.sqrt(np.square(error).mean(axis=0)).tolist(),
              "output_min": array.min(axis=0).tolist(), "output_max": array.max(axis=0).tolist()})
        print("inferred", i, elapsed, flush=True)
        figs, axes = plt.subplots(3, 2, figsize=(11, 7), sharex=True)
        for j, ax in enumerate(axes.flat):
            ax.plot(np.arange(50) / FPS, reference[:, j], label="Recorded reference")
            ax.plot(np.arange(50) / FPS, array[:, j], label="Offline model")
            ax.set_title(inputs["dataset"]["features"]["action"]["names"][j])
            ax.grid(alpha=.3)
        axes.flat[0].legend()
        figs.supxlabel("Time from observation at 20 Hz (s)")
        figs.supylabel("Dataset action scale (unit not verified)")
        figs.tight_layout()
        figs.savefig(OUT / f"frame-{i:04d}-prediction.png", dpi=150)
        plt.close(figs)
    save("cpu-inference.json", {"device": "cpu", "threads": torch.get_num_threads(),
         "load_with_processors_s": load_seconds, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
         "versions": {name: importlib.metadata.version(name) for name in
                     ["lerobot", "torch", "torchvision", "transformers", "pyarrow", "av", "matplotlib"]},
         "samples": values})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["data", "predict"])
    phase = parser.parse_args().phase
    if not (ROOT / "outputs").is_dir():
        raise RuntimeError("F drive output root missing")
    OUT.mkdir(exist_ok=True)
    (extract if phase == "data" else predict)()


if __name__ == "__main__":
    main()
