"""离线读取 LeRobot v2.1，输出质量证据和可回放的 episode 清单。"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from app.control import Calibration
from ._pi0 import offline


def check(root: Path, repo_id: str, width: int, calibration: dict | None = None) -> dict:
    from lerobot.common.datasets.lerobot_dataset import LeRobotDataset

    if calibration:
        Calibration(**calibration).validate(width)
    pending = list((root / "capture_diagnostics").glob("*.pending"))
    if pending:
        raise ValueError("存在未完成 episode")
    if not (root / "meta/info.json").is_file():
        raise ValueError("缺少本地数据集元数据")
    info = json.loads((root / "meta/info.json").read_text())
    if info["codebase_version"] != "v2.1":
        raise ValueError("数据集版本须为 v2.1")
    sources = list((root / "capture_diagnostics").glob("episode_*.jsonl"))
    dataset = LeRobotDataset(repo_id, root=root, local_files_only=True, video_backend="pyav")
    cameras = [key for key in dataset.features if key.startswith("observation.images.")]
    if not cameras:
        raise ValueError("缺少相机字段")
    counts, tasks, resolutions = Counter(), set(), {}
    prior_actions, action_min, action_max, hashes = {}, [float("inf")] * width, [-float("inf")] * width, {}
    for index_in_dataset in range(len(dataset)):
        row = dataset[index_in_dataset]
        episode = int(row["episode_index"])
        index = counts[episode]
        if int(row["frame_index"]) != index or abs(float(row["timestamp"]) - index / dataset.fps) > 1e-4:
            raise ValueError("丢帧或媒体时钟不连续")
        counts[episode] += 1
        if not row["task"].strip():
            raise ValueError("任务为空")
        tasks.add(row["task"])
        digest = hashes.setdefault(episode, hashlib.sha256())
        digest.update(row["task"].encode())
        for key in ("observation.state", "action"):
            data = row[key]
            if tuple(data.shape) != (width,) or not data.isfinite().all().item():
                raise ValueError(f"{key} 维度或有限数检查失败")
            values = data.tolist()
            if calibration and any(not low <= value <= high for value, low, high in
                                   zip(values, calibration["lower"], calibration["upper"])):
                raise ValueError("关节超限")
            if key == "action":
                if calibration and episode in prior_actions and any(
                        abs(a - b) > limit for a, b, limit in
                        zip(values, prior_actions[episode], calibration["max_delta"])):
                    raise ValueError("动作步幅超限")
                prior_actions[episode] = values
                action_min = [min(x, y) for x, y in zip(action_min, values)]
                action_max = [max(x, y) for x, y in zip(action_max, values)]
            digest.update(data.numpy().tobytes())
        for key in cameras:
            image = row[key]
            if image.ndim != 3 or image.shape[0] != 3 or not image.isfinite().all().item():
                raise ValueError("相机图像契约错误")
            shape = tuple(image.shape[-2:])
            if resolutions.setdefault(key, shape) != shape:
                raise ValueError("同一相机的分辨率变化")
            digest.update(image.numpy().tobytes())
    if not counts or len(counts) != dataset.meta.total_episodes:
        raise ValueError("episode 数量与元数据不一致")
    if len({digest.hexdigest() for digest in hashes.values()}) != len(hashes):
        raise ValueError("检测到内容重复 episode")
    for path in sources:
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        episode = int(path.stem.split("_")[-1])
        stamps = [row["sample_monotonic_ns"] for row in rows]
        if (len(rows) != counts[episode]
                or any(row["episode_index"] != episode or row["frame_index"] != i
                       for i, row in enumerate(rows))
                or (any(stamp is not None for stamp in stamps) and (
                    any(type(stamp) is not int for stamp in stamps)
                    or any(a >= b for a, b in zip(stamps, stamps[1:]))))):
            raise ValueError("实际采样记录缺失或不连续")
    if any(not math.isfinite(value) for value in action_min + action_max):
        raise ValueError("没有可回放的动作")
    return {"format": "v2.1", "source": ("SYNTHETIC" if (root / "SYNTHETIC_TEST.json").exists()
                                         or root.name.startswith("SYNTHETIC_TEST") else "UNREVIEWED"),
            "episodes": dict(counts), "frames": sum(counts.values()), "fps": dataset.fps,
            "width": width, "cameras": resolutions, "tasks": sorted(tasks),
            "action_min": action_min, "action_max": action_max, "timing_sidecars": len(sources),
            "calibration_checked": bool(calibration), "replay": "offline_review_only"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--repo-id", default="local/SYNTHETIC_TEST")
    parser.add_argument("--calibration", type=Path, help="已验收的 Calibration JSON")
    parser.add_argument("--width", type=int, choices=(6, 12), default=6)
    args = parser.parse_args()
    offline()
    try:
        calibration = json.loads(args.calibration.read_text()) if args.calibration else None
        print(json.dumps(check(args.root, args.repo_id, args.width, calibration), ensure_ascii=False))
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        parser.exit(2, f"质量检查停止：{exc}\n")


if __name__ == "__main__":
    main()
