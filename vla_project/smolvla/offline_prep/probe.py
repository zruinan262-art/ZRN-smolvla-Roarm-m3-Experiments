"""001.0 仅记录本次转换和本地预检的实际依赖及来源。"""
from __future__ import annotations

from importlib import metadata as md
import inspect
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from common import BASE, PROJECT, MANIFEST, VLA, LOCK, RUN, sha, read, write, digest


def main():
    from lerobot.datasets.lerobot_dataset import LeRobotDataset, CODEBASE_VERSION
    from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
    from lerobot.policies.factory import make_pre_post_processors
    import torch
    import av
    source = VLA / "smolvla/configs/lerobot-8352ca62.tar.gz"
    files = {}
    import lerobot
    root = Path(lerobot.__file__).parent
    # 对比快照和环境中的实际模块，版本号本身不足以确认接口。
    with tarfile.open(source, "r:gz") as archive:
        for name in ("datasets/lerobot_dataset.py", "datasets/dataset_writer.py", "datasets/dataset_reader.py",
                     "scripts/lerobot_train.py", "policies/smolvla/modeling_smolvla.py"):
            blob = archive.extractfile("lerobot-8352ca62/src/lerobot/"+name).read()
            files[name] = dict(sha256=sha(root/name), matches_source=digest(blob)==sha(root/name))
    calls = [LeRobotDataset.create, LeRobotDataset.add_frame, LeRobotDataset.save_episode, LeRobotDataset.finalize,
             LeRobotDataset.__init__, SmolVLAPolicy.predict_action_chunk, SmolVLAPolicy.forward, make_pre_post_processors]
    base = read(BASE / "manifests/lerobot--smolvla_base.json")
    folder = BASE / "models/smolvla_base" / base["sha"]
    missing = {f["rfilename"]: f["size"] for f in base["siblings"] if
               (f["rfilename"].startswith("policy_") or f["rfilename"] in ("config.json", "model.safetensors"))
               and not (folder / f["rfilename"]).is_file()}
    gpu_log = BASE.parent / "Toolchain/outputs/SW-EXT-SETUP-001/gpu/nvidia-smi.log"
    try:
        live = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
                               "--format=csv"], text=True, capture_output=True, timeout=10)
        nvml = dict(exit=live.returncode, result=(live.stdout or live.stderr).strip()[:500])
    except (OSError, subprocess.TimeoutExpired) as e:
        nvml = dict(error=type(e).__name__)
    lock = {dist.metadata["Name"].lower(): dist.version for dist in reversed(list(md.distributions()))}
    (MANIFEST/"requirements.lock").write_text("".join(f"{k}=={v}\n" for k,v in sorted(lock.items())))
    version = dict(run_id=RUN, executable=sys.executable, python=sys.version, dataset_format=CODEBASE_VERSION,
                   lerobot=md.version("lerobot"), source="8352ca62", source_archive_sha256=sha(source),
                   source_check=files, torch=torch.__version__, torch_cuda=torch.version.cuda,
                   historical_gpu=gpu_log.read_text().splitlines()[:2], nvidia_smi=nvml,
                   cpu_count=len(os.sched_getaffinity(0)), pyav=av.__version__, free=shutil.disk_usage(PROJECT).free,
                   interface={f.__qualname__:str(inspect.signature(f)) for f in calls},
                   default_base_dir=str(folder), missing=missing, missing_bytes=sum(missing.values()),
                   base_config=read(folder/"config.json"), weights_downloaded=False, **LOCK)
    write(MANIFEST / "environment.json", version)
    print(version["missing"], version["source_check"], nvml)


if __name__ == "__main__":
    main()
