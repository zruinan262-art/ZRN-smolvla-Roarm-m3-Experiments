"""M3S-SMOL-TRAIN-001 的本地数据约定。与相机、控制板和 Action Adapter 完全分离。"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import tempfile

ID = "M3S-SMOL-TRAIN-001"
VLA = Path(__file__).resolve().parents[2]
BASE = Path("/mnt/f/VLA_Resources/SmolVLA")
PROJECT = BASE / ID
RUN = os.getenv("M3S_RUN_ID", "prep-20261217T101359Z")
if not RUN.isascii() or not RUN.replace("-", "").replace("_", "").isalnum() or len(RUN)>72:
    raise ValueError("run_id 格式错误")
OUT = PROJECT / "reports" / RUN
MANIFEST = PROJECT / "manifests" / RUN
DERIVED = PROJECT / "derived" / RUN
SYNTH = PROJECT / "datasets/SYNTHETIC_TEST" / RUN
NAMES = ["base.pos", "shoulder.pos", "elbow.pos", "wrist.pos", "roll.pos", "gripper.pos"]
HISTORY = BASE / "outputs/M3S-PHONE-001"
DEMO = HISTORY / "phone-3fImHJ4k"
SECOND = HISTORY / "phone-2az2lky5"
TASK = "Put the red ball into the left basket."
JOINTS = ["base", "shoulder", "elbow", "wrist_pitch", "wrist_roll", "gripper"]
FRONT = "observation.images.front"
STATE = "observation.state"
ROI = (800, 4, 1088, 1055)
LOCK = {"action_adapter": "LOCKED", "hardware_approved": False, "actuator_commands": 0}
SEED = 20261216
NS = 1_000_000_000


def inside(path, parent, *, allow_root=False):
    """只准在指定子树内落盘，防止 ../、绝对路径和现有符号链接改变输出位置。"""
    p, root = Path(path).resolve(), Path(parent).resolve()
    if not root.is_relative_to(Path("/mnt/f/VLA_Resources")) or not p.is_relative_to(root):
        raise ValueError(f"F 盘目录越界 {p}")
    if p == root and not allow_root:
        raise ValueError("需要明确的子目录或文件名")
    return p


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def records(path):
    with Path(path).open(encoding="utf-8") as src:
        return [json.loads(line) for line in src if line.strip()]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as src:
        for b in iter(lambda: src.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write(path, obj):
    """只有完整的、无 NaN/Inf 的结果才能替换同一份派生索引。"""
    dest = inside(path, PROJECT)
    data = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=dest.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, dest)


def jpeg(src, row):
    src.seek(row["offset"])
    buf = src.read(row["length"])
    if len(buf) != row["length"] or digest(buf) != row["sha256"]:
        raise ValueError(f"JPEG 校验失败，偏移 {row['offset']}")
    return buf
