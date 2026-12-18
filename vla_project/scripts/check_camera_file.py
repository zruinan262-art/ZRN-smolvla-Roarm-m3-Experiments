"""离线相机帧诊断。仅打开普通本地视频文件。"""
import argparse
import json
from pathlib import Path
import time


def inspect(path: Path, image_path: Path | None) -> dict:
    import cv2

    if not path.is_file() or path.resolve().is_relative_to(Path("/dev")):
        raise ValueError("只允许离线普通视频文件")
    capture = cv2.VideoCapture(str(path.resolve()))
    try:
        if not capture.isOpened():
            raise ValueError("离线文件无法解码")
        fps, expected = capture.get(cv2.CAP_PROP_FPS), int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        timestamps, decoded, shape = [], 0, None
        while True:
            success, bgr = capture.read()
            if not success:
                break
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            if shape is None:
                shape = rgb.shape
                if image_path:
                    if image_path.exists() or not cv2.imwrite(str(image_path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)):
                        raise ValueError("样帧保存失败或目标已存在")
            if rgb.shape != shape:
                raise ValueError("视频分辨率变化")
            timestamps.append(time.monotonic_ns())
            decoded += 1
        if not decoded:
            raise ValueError("视频无可解码帧")
        return {"source": "offline_file", "fps": fps, "decoded": decoded, "declared_frames": expected,
                "frame_count_gap": expected - decoded if expected > 0 else None,
                "rgb_hwc": shape, "feature": "observation.images.camera_a",
                "decode_monotonic_ns": [timestamps[0], timestamps[-1]]}
    finally:
        capture.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--sample", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.input, args.sample)))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"离线相机检查失败：{exc}\n")


if __name__ == "__main__":
    main()
