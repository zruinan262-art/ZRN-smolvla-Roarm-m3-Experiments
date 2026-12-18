"""仅检查解释器、包元数据和工具路径。"""
import argparse
import importlib.util
import os
import json
from pathlib import Path
import shutil
import sys

from app.policy import verify_source


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("local-cpu", "cloud-cuda"), default="local-cpu")
    parser.add_argument("--source", type=Path, default=Path.home() / "lerobot_waveshare")
    args = parser.parse_args()
    packages = {name: importlib.util.find_spec(name) is not None for name in
                ("torch", "torchvision", "transformers", "safetensors", "lerobot", "cv2", "roarm_sdk", "zmq", "av")}
    try:
        verify_source(args.source)
        source = "fixed"
    except (RuntimeError, OSError) as exc:
        source = str(exc)
    print(json.dumps({"profile": args.profile, "python": sys.version.split()[0], "prefix": sys.prefix,
                      "pythonpath_set": bool(os.environ.get("PYTHONPATH")), "packages": packages,
                      "ffmpeg": shutil.which("ffmpeg"), "source": source,
                      "compute_check": "scripts.check_runtime"}, ensure_ascii=False))
    return 0 if source == "fixed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
