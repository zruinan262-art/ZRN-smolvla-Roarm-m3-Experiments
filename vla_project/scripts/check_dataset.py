"""用官方 v2.1 API 保存、重开并验证隔离的 SYNTHETIC_TEST episode。"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

from app.data import DatasetAdapter

TASK = "SYNTHETIC_TEST：把测试图像中的蓝色方块移到模拟托盘。"
CAMERA = "observation.images.synthetic_test"
FPS = 10


def verify_encoder() -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("官方视频写入需要 PATH 中的 FFmpeg")
    result = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], check=True,
                            capture_output=True, text=True, timeout=10)
    if "libsvtav1" not in result.stdout:
        raise ValueError("FFmpeg 缺少 libsvtav1，官方视频路径无法验收")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="名称以 SYNTHETIC_TEST 开头的新目录")
    parser.add_argument("--images-only", action="store_true", help="仅图像/Parquet 测试，不计视频通过")
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", WANDB_MODE="disabled")
    try:
        root = args.root.resolve()
        if not root.name.startswith("SYNTHETIC_TEST") or root.exists():
            raise ValueError("请选择新的 SYNTHETIC_TEST* 目录")
        import numpy as np
        from lerobot.common.datasets.lerobot_dataset import LeRobotDataset
        if not args.images_only:
            verify_encoder()
        repo_id = "local/SYNTHETIC_TEST"
        adapter = DatasetAdapter.create(root, repo_id, 6, FPS, {CAMERA: (64, 64)},
                                        use_videos=not args.images_only)
        (root / "SYNTHETIC_TEST.json").write_text(json.dumps({"purpose": "integration-only",
                                            "real_demonstration": False, "task": TASK}, ensure_ascii=False))
        for i in range(6):
            state = np.arange(6, dtype=np.float32) + i
            action = state + 0.25
            rgb = np.full((64, 64, 3), i * 20, dtype=np.uint8)
            # 固定帧率的合成样本由官方 API 根据 frame_index / fps 生成时间戳。
            adapter.dataset.add_frame({"observation.state": state, "action": action,
                                       CAMERA: rgb, "task": TASK})
        adapter.dataset.save_episode()
        readback = LeRobotDataset(repo_id, root=root, video_backend="pyav", local_files_only=True)
        sample = readback[3]
        codebase_version = readback.meta.info["codebase_version"]
        if (codebase_version != "v2.1" or len(readback) != 6
                or readback.meta.total_episodes != 1 or sample["task"] != TASK
                or abs(float(sample["timestamp"]) - 0.3) > 1e-5
                or tuple(sample[CAMERA].shape) != (3, 64, 64)
                or not np.allclose(sample[CAMERA], 60 / 255, atol=4 / 255)
                or not np.allclose(sample["observation.state"], np.arange(6) + 3)
                or not np.allclose(sample["action"], np.arange(6) + 3.25)):
            raise ValueError("官方数据集回读契约不符")
        for key, delta in (("observation.state", 0), ("action", 0.25)):
            stat = readback.meta.stats[key]
            if not np.allclose(stat["mean"], np.arange(6) + 2.5 + delta) or not np.all(np.asarray(stat["std"]) > 0):
                raise ValueError(f"归一化统计不符：{key}")
        parquet, video = list(root.rglob("*.parquet")), list(root.rglob("*.mp4"))
        if not parquet or (not args.images_only and not video) or not (root / "meta/episodes_stats.jsonl").is_file():
            raise ValueError("缺少 Parquet、视频或统计文件")
        print(json.dumps({"tag": "SYNTHETIC_TEST", "version": codebase_version,
                          "frames": len(readback), "episodes": readback.meta.total_episodes, "task": TASK,
                          "parquet": len(parquet), "video": len(video), "stats": "verified"}, ensure_ascii=False))
    except (ValueError, RuntimeError, OSError, ImportError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"数据集验收失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
