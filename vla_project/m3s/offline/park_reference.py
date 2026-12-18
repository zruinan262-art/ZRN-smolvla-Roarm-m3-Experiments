"""M3S-002.1-PARK-001。仅用保存的 CAM-001 原图对照收拢外形。

没有设备接口。单幅图不能判定关节角、支撑、静止或断电安全。
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np


FOLDER = Path("/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001")
REFERENCE_SHA256 = "c3a709cd12b45543b20d37c4bd65beaf3afc1028353daa1f51a22e8ee496a756"
# 参考帧 99418 用本次 Vision 框截取。这里固定其原图坐标，不修改任何 ROI 配置。
FRAME_RECT = (416, 4, 1088, 1055)
WINDOWS = {
    "base": (82, 611, 201, 727),
    "folded_forearm": (218, 284, 323, 466),
    "gripper": (200, 463, 320, 625),
    "extended_arm_region": (365, 157, 940, 357),
}


def compare(raw_bgr):
    """输入未经缩放、旋转及去畸变的原图。返回局部暗色轮廓重合率供人工复核。"""
    if (not isinstance(raw_bgr, np.ndarray) or raw_bgr.dtype != np.uint8
            or raw_bgr.shape != (1080, 1920, 3)):
        raise ValueError("需要 1920×1080 的原生 BGR 图像")
    stored = (FOLDER / "park-reference.png").read_bytes()
    if hashlib.sha256(stored).hexdigest() != REFERENCE_SHA256:
        raise ValueError("参考图已改变")
    ref = cv2.imdecode(np.frombuffer(stored, np.uint8), cv2.IMREAD_COLOR)
    x, y, w, h = FRAME_RECT
    if ref is None or ref.shape != (h, w, 3):
        raise ValueError("参考图尺寸无效")
    old = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY)
    new = cv2.cvtColor(raw_bgr[y:y+h, x:x+w], cv2.COLOR_BGR2GRAY)
    parts = {}
    for name, (x0, y0, x1, y1) in WINDOWS.items():
        # 固定曝光条件下粗分黑色部件。背景、衣袖、线缆和阴影也会产生暗像素。
        region = np.s_[y0:y1, x0:x1]
        a, b = old[region] < 65, new[region] < 65
        union = int(np.count_nonzero(a | b))
        parts[name] = {
            "reference_dark_fraction": float(a.mean()),
            "current_dark_fraction": float(b.mean()),
            "dark_mask_iou": float(np.count_nonzero(a & b) / union) if union else None,
        }
    # 不设自动通过阈值。即使图像与参考完全一致，仍未知实体间隙及失电承重。
    return {"id": FOLDER.name, "scope": "VISUAL_COMPARISON_ONLY", "regions": parts,
            "joint_target_rad": None, "poweroff_authorized": False, "actuator_commands": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw_image", type=Path, help="相同机位的 1080p CAM-001 原图文件")
    path = parser.parse_args().raw_image
    if not path.is_file():
        parser.error("缺少原图文件")
    raw = cv2.imread(str(path), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    print(json.dumps(compare(raw), indent=2, allow_nan=False))
