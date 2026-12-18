"""不构造模型或机械臂，检查本地 CPU、独立 CUDA 和视频依赖。"""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def test_video(av, np) -> dict:
    with TemporaryDirectory() as directory:
        path = str(Path(directory) / "roundtrip.mp4")
        with av.open(path, "w") as container:
            stream = container.add_stream("mpeg4", rate=10)
            stream.width, stream.height, stream.pix_fmt = 32, 32, "yuv420p"
            frame = av.VideoFrame.from_ndarray(np.full((32, 32, 3), 64, dtype=np.uint8), format="rgb24")
            for packet in stream.encode(frame):
                container.mux(packet)
            for packet in stream.encode():
                container.mux(packet)
        with av.open(path) as container:
            frames = list(container.decode(video=0))
        if len(frames) != 1 or frames[0].to_ndarray(format="rgb24").shape != (32, 32, 3):
            raise ValueError("PyAV MPEG-4 回读失败")
    try:
        av.Codec("libsvtav1", "w")
        pyav_svt = True
    except (LookupError, ValueError, RuntimeError):
        pyav_svt = False
    ffmpeg = shutil.which("ffmpeg")
    encoders = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True,
                              text=True, timeout=10) if ffmpeg else None
    return {"pyav_mpeg4_roundtrip": True, "pyav_libsvtav1": pyav_svt,
            "ffmpeg": ffmpeg, "ffmpeg_libsvtav1": bool(encoders and encoders.returncode == 0
                                                     and "libsvtav1" in encoders.stdout)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("local-cpu", "cloud-cuda"), default="local-cpu")
    args = parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", WANDB_MODE="disabled")
    try:
        import torch
        import torchvision
        import numpy as np
        import cv2
        import av
        import lerobot
        from lerobot.common.policies.pi0.configuration_pi0 import PI0Config
        from lerobot.common.policies.pi0.modeling_pi0 import PI0Policy

        local = args.profile == "local-cpu"
        if local and torch.version.cuda is not None:
            raise ValueError("本地 profile 要求 CPU wheel")
        if not local and not (torch.cuda.is_available() and torch.cuda.is_bf16_supported(including_emulation=False)):
            raise ValueError("云端 profile 要求 CUDA 和 BF16")
        device = "cpu" if local else "cuda"
        if (torch.arange(4, device=device) ** 2).sum().item() != 14:
            raise ValueError("张量计算失败")
        if not local:
            matrix = torch.ones((16, 16), dtype=torch.bfloat16, device=device)
            if (matrix @ matrix)[0, 0].item() != 16:
                raise ValueError("CUDA BF16 矩阵计算失败")
        if cv2.cvtColor(np.zeros((2, 2, 3), dtype=np.uint8), cv2.COLOR_RGB2GRAY).shape != (2, 2):
            raise ValueError("OpenCV 运算失败")
        cfg = PI0Config(device=device)
        if cfg.type != "pi0" or PI0Policy.config_class is not PI0Config:
            raise ValueError("π0 配置注册不一致")
        if local:
            # 子进程拦截 Python 层设备路径与建立网络，导入模块但不调用 SDK 构造器。
            subprocess.run([sys.executable, "-I", "-B", "-c", """
import os, sys
def guard(event, args):
    if event == 'socket.__new__':
        raise RuntimeError('SDK import attempted to open a socket')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        if os.fsdecode(args[0]).startswith(('/dev/tty', '/dev/serial', '/dev/video')):
            raise RuntimeError('SDK import attempted to open a device')
sys.addaudithook(guard)
from roarm_sdk.roarm import roarm
assert callable(roarm)
"""], check=True, timeout=20)
        packages = ["torch", "torchvision", "numpy", "opencv-python", "av", "lerobot",
                    "transformers", "safetensors", "draccus", "pyzmq"] + (["roarm-sdk"] if local else [])
        video = test_video(av, np)
        if not local and not video["ffmpeg_libsvtav1"]:
            raise ValueError("云端 FFmpeg 缺少 libsvtav1")
        print(json.dumps({"profile": args.profile, "packages": {p: version(p) for p in packages},
                          "lerobot_path": lerobot.__file__, "video": video}))
    except (ImportError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, f"运行验收失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
