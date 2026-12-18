#!/usr/bin/env python3
"""只读核对公开标定资料。输入目录包含按 Revision 固定的文件。"""
import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("index", type=Path)
    args = parser.parse_args()
    records = json.loads(args.index.read_text())
    for record in records:
        content = (args.sources / record["artifact"]).read_bytes()
        blob_header = f"blob {len(content)}\0".encode()
        if (hashlib.sha256(content).hexdigest() != record["sha256"]
                or hashlib.sha1(blob_header + content).hexdigest() != record["blob"]):
            raise ValueError(f"完整性校验失败 {record['artifact']}")

    # POS 数据按总线 ID 顺序排列，包含两只肩舵机。按源码选取主动肩和第 4 列肘。
    report = args.sources / "aimeesmallbeck/calibration_measurements_2026-05-11.md"
    tick_rad = math.tau / 4096
    anchors = []
    for match in re.findall(r"POS:<([\d,]+)>", report.read_text()):
        base, shoulder, driven, elbow, wrist, roll, gripper = map(int, match.split(","))
        alpha = (shoulder - 2047) * tick_rad
        beta = (elbow - 1024) * tick_rad
        wrist_rad = (wrist - 2047) * tick_rad
        anchors.append({
            "ticks_in_bus_order": [base, shoulder, driven, elbow, wrist, roll, gripper],
            "yaw_alpha_beta_wrist_rad": [(2047 - base) * tick_rad, alpha, beta, wrist_rad],
            "pitch_rad": wrist_rad + alpha + beta - math.pi / 2,
        })
    if len(anchors) != 5:
        raise ValueError("预期五条公开测量记录")
    # 比较以 2048 为中心的舵机角加一次 π/2，与以 1024 为零的肘角。
    elbow_error = max(
        abs((p - 2048) * tick_rad + math.pi / 2 - (p - 1024) * tick_rad)
        for p in range(4096)
    )
    if elbow_error > 1e-12:
        raise ValueError("J3 表达式不等价")

    ramps = {}
    for joint in ("elbow", "gripper"):
        path = (args.sources / "ghostpai/paired/roarm_m3_pro_trajectories"
                / "ramp_logs" / f"ramp_{joint}.csv")
        with path.open(newline="") as file:
            values = [float(row[f"q_{joint}"]) for row in csv.DictReader(file)]
        ramps[joint] = {"rows": len(values), "minimum": min(values), "maximum": max(values)}

    result = {
        "verified_public_files": len(records),
        "tick_rad": tick_rad,
        "j3_equivalence_ticks": 4096,
        "j3_equivalence_max_error_rad": elbow_error,
        "aimee_marker_anchors": anchors,
        "aimee_j6_endpoint_ticks_open_close": [853, 2061],
        "aimee_j6_commanded_servo_travel_rad": (2061 - 853) * tick_rad,
        "ghost_ramp_q_ranges": ramps,
        "new_dataset_candidates": [],
        "new_dataset_regression": {"status": "SKIPPED_NO_EVIDENCE_QUALIFIED_MAPPING",
                                   "episodes_processed": 0, "frames_processed": 0},
        "actual_control_commands": 0,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
