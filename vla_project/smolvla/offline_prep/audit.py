"""001.1 重新核对 12 月 17 日的两个归档会话。不从按键、相邻姿态或模型补写动作。"""
from __future__ import annotations

import csv
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

import cv2
import numpy as np

from common import DEMO, SECOND, ID, OUT, LOCK, VLA, JOINTS, ROI, NS, TASK, read, records, sha, digest, write


def stat(a):
    return dict(zip(("min", "p50", "p95", "p99", "max"),
                    np.round(np.percentile(a, [0, 50, 95, 99, 100]), 5).tolist()))


def nearest(query, reference):
    """两个时钟必须来自同一主机单调时间。不要使用会回拨的 WSL 日历时钟。"""
    idx = np.searchsorted(reference, query)
    lo = np.maximum(idx - 1, 0)
    hi = np.minimum(idx, len(reference) - 1)
    return np.where(abs(query - reference[lo]) <= abs(reference[hi] - query), lo, hi)


def timing(t):
    dt = np.diff(t)
    return {"samples": len(t), "seconds": round(float(t[-1] - t[0]) / NS, 6),
            "effective_hz": round(float((len(t) - 1) * NS / (t[-1] - t[0])), 5),
            "nonincreasing": int((dt <= 0).sum()), "interval_ms": stat(dt / 1e6)}


def kst(ns):
    return datetime.fromtimestamp(ns / NS, timezone(timedelta(hours=9))).isoformat(timespec="milliseconds")


def limits():
    # URDF 只作诊断筛查。S 夹爪用 SDK 开度 π-g 对照第六列，保留未经裁剪的线值。
    model = VLA.parent / "src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro"
    joints = ET.parse(model).findall("joint[@type='revolute']")
    return np.array([[float(j.find("limit").attrib[k]) for j in joints] for k in ("lower", "upper")])


def image_scan(folder, frames):
    pos = 0
    corrupt, sharp, brightness, shadow, clipped = [], [], [], [], []
    combined = hashlib.sha256()
    # 只顺序读一次 MJPEG。每帧验证摘要、尺寸及可解码性，再统一按 1/4 分辨率评价亮度和清晰度。
    with (folder / "frames.mjpg").open("rb") as f:
        for n, row in enumerate(frames):
            if row["offset"] != pos:
                raise ValueError(f"非连续偏移 {n}")
            data = f.read(row["length"])
            combined.update(data)
            pos += len(data)
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_4)
            if (digest(data) != row["sha256"] or image is None or image.shape != (270, 480)
                    or not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9")):
                corrupt.append(n)
                continue
            roi = image[1:265, 200:472]
            sharp.append(cv2.Laplacian(roi, cv2.CV_32F).var())
            brightness.append(roi.mean())
            shadow.append((roi < 5).mean())
            clipped.append((roi > 250).mean())
        if f.read(1):
            raise ValueError("流末端发现无索引原图")
    old = folder / "review/video.json"
    expected = read(old).get("sha256_all_source_jpegs") if old.is_file() else None
    return dict(bytes=pos, sha256=combined.hexdigest(), indexed=len(frames),
                hash_matches_prior=combined.hexdigest() == expected if expected else None,
                invalid_indices=corrupt, decoded_valid=len(sharp), roi_gray_mean=stat(brightness),
                roi_dark_fraction=stat(shadow), roi_highlight_fraction=stat(clipped),
                laplacian_var_quarter_scale=stat(sharp), duplicate_hashes=len(frames)-len({f["sha256"] for f in frames}))


def predictions(folder, states, frames):
    verified = []
    index = {f["camera"]["sample_sequence"]: f for f in frames}
    for row in read(folder / "review/model-comparison.json")["samples"]:
        d = folder / row["id"]
        p, ob = read(d / "prediction.json"), read(d / "observation.json")
        a = np.array(p["dataset_prediction"])
        if not (sha(d / "raw.jpg") == p["image_sha256"] == ob["sha256"] ==
                index[row["source_camera_frame"]]["sha256"]
                and sha(d / "observation.json") == p["observation_sha256"]
                and states[row["sample_index"]]["positions_rad"] == ob["wire_state"]["positions_rad"]
                and p["action_adapter"] == "LOCKED" and p["actuator_commands"] == 0
                and p["task"] == TASK and a.shape == (50, 6) and np.isfinite(a).all()):
            raise ValueError(f"旁观预测溯源失败 {d.name}")
        verified.append(row["id"])
    return verified


def session(folder):
    meta, summary = read(folder / "session.json"), read(folder / "summary.json")
    frames, states = records(folder / "frames.jsonl"), records(folder / "states.jsonl")
    if not (meta["wire_joint_order"] == JOINTS and meta["task"] == TASK and
            tuple(meta["policy_roi"]["xywh"]) == ROI and all(meta[k] == v for k, v in LOCK.items())):
        raise ValueError("非预期会话配置")
    ct = np.array([f["camera"]["monotonic_ns"] for f in frames], dtype=np.int64)
    ft = np.array([f["host_rx_ns"] for f in frames], dtype=np.int64)
    st = np.array([x["received_monotonic_ns"] for x in states], dtype=np.int64)
    seq = np.array([f["camera"]["sample_sequence"] for f in frames])
    q = np.array([s["positions_rad"] for s in states])
    if q.shape != (len(states), 6) or not np.isfinite(q).all() or min(np.diff(ft).min(), np.diff(st).min()) <= 0:
        raise ValueError("六轴或主机单调时间异常")
    sdk = q.copy()
    sdk[:, -1] = np.pi - q[:, -1]
    lower, upper = limits()
    dt = np.abs(ft[nearest(st, ft)] - st) / 1e6
    inverse = np.abs(st[nearest(ft, st)] - ft) / 1e6
    warnings = [i for i, s in enumerate(states) if s["overtemperature"] or s["overcurrent"] or s["voltage_alarm"]]
    rejected = ["NO_DISPATCHED_TARGETS", "SPARSE_FEEDBACK", "CAPTURE_SYNC_UNVERIFIED",
                "NO_COMPLETE_GRASP_RELEASE" if folder == DEMO else "POST_TASK_INTERRUPTED"]
    result = dict(session=folder.name, start_kst=kst(frames[0]["camera"]["wall_ns"]),
                  end_kst=kst(frames[-1]["camera"]["wall_ns"]), end_reason=summary["reason"],
                  camera=timing(ct), host_camera=timing(ft), feedback=timing(st),
                  camera_sequence_gaps=int(np.maximum(np.diff(seq)-1, 0).sum()),
                  sequence_backtracks=int((np.diff(seq) <= 0).sum()),
                  host_wall_frame_backtracks=int((np.diff([f["host_wall_ns"] for f in frames]) <= 0).sum()),
                  host_wall_state_backtracks=int((np.diff([s["host_wall_ns"] for s in states]) <= 0).sum()),
                  alarm_indices=warnings, wire_rad_min=q.min(0).tolist(), wire_rad_max=q.max(0).tolist(),
                  sdk_rad_min=sdk.min(0).tolist(), sdk_rad_max=sdk.max(0).tolist(),
                  unchanged_neighbors=int(np.all(np.diff(q, axis=0) == 0, axis=1).sum()),
                  max_absolute_step_rad=np.abs(np.diff(q, axis=0)).max(0).tolist(),
                  urdf_screen_outside_per_joint=((sdk < lower) | (sdk > upper)).sum(0).tolist(),
                  state_nearest_rgb_ms=stat(dt), rgb_nearest_state_ms=stat(inverse),
                  states_with_image_50ms=int((dt <= 50).sum()),
                  frames_near_state_50ms=int((inverse <= 50).sum()),
                  unmatched_state_indices=np.flatnonzero(dt > 50).tolist(),
                  exposure_sync_verified=False, sent_action_rows=0, training_episodes=0,
                  image_integrity=image_scan(folder, frames), disposition="QUARANTINE_REFERENCE_ONLY",
                  rejection=rejected, raw_indexes={k: sha(folder/k) for k in ("states.jsonl", "frames.jsonl", "session.json")})
    if folder == DEMO:
        with (folder / "review/presses.csv").open(encoding="utf-8-sig") as f:
            presses = list(csv.DictReader(f))
        n = sum(p["资料范围"] == "有电脑记录" for p in presses)
        result["phone"] = dict(total=len(presses), approx_overlap=n, phone_only=len(presses)-n,
                               init=sum(p["按键"] == "INIT" for p in presses), timing="APPROXIMATE_ONLY")
        result["diagnostic_predictions"] = predictions(folder, states, frames)
        result["prior_geometry_flags"] = read(folder / "review/analysis.json")["table_screen"]
    return result


def main():
    if (OUT/"audit.json").is_file():
        print("沿用现有审计",OUT/"audit.json")
        return
    cv2.setNumThreads(1)
    rows = []
    for folder in (DEMO, SECOND):
        a = session(folder)
        rows.append(a)
        print(folder.name, a["camera"], a["feedback"], a["states_with_image_50ms"],
              a["image_integrity"]["decoded_valid"], flush=True)
    write(OUT / "audit.json", dict(id=ID + ".1", **LOCK, source="M3S-PHONE-001/002",
          role="OFFLINE_REFERENCE", sessions=rows, training_episodes=0,
          action_rule="Never substitute observations, UI events or predictions for transmitted targets."))
    for a in rows:
        write(OUT / "quarantine" / (a["session"] + ".json"),
              {k: a[k] for k in ("session", "disposition", "rejection", "raw_indexes")})


if __name__ == "__main__":
    main()
