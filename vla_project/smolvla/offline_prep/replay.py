"""001.5 用既有 Waveshare Rerun 离线回放。既不创建控制客户端，也不调用机器人 replay。"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess
import sys

import cv2
import numpy as np
import pyarrow.parquet as pq
import rerun as rr
import rerun.blueprint as bp

from common import OUT, PROJECT, BASE, ID, LOCK, DEMO, SECOND, JOINTS, FRONT, STATE, NS, TASK, read, records, jpeg, sha, write, inside

ROOT = OUT / "replay"


def at(seconds):
    rr.set_time("episode_time", duration=float(seconds))


def points(group, values):
    # 单独记录每个反馈点。中断和采样空白处不能补值。
    for key, value in zip(JOINTS, values, strict=True):
        rr.log(f"/joints/{key}/{group}", rr.Scalars(float(value)))


def overlay(name, seconds):
    rr.log("/events", rr.TextLog(f"{seconds:8.2f}s  {name}"))


def start(name, description, labels):
    ROOT.mkdir(parents=True, exist_ok=True)
    final = inside(ROOT / (name + ".rrd"), ROOT)
    pending = final.with_suffix(".building.rrd")
    if final.exists() or pending.exists():
        raise ValueError("先前回放保留。需要新版本请指定未使用的 M3S_RUN_ID")
    rr.init("M3S Offline", recording_id=f"{ID}-{name}", spawn=False, strict=True)
    rr.save(pending, default_blueprint=bp.Blueprint(bp.Vertical(
        bp.Horizontal(bp.Spatial2DView(origin="/camera", name="CAM-001"),
                      bp.Vertical(bp.TextDocumentView(origin="/info", name="来源 · LOCKED"),
                                  bp.TextLogView(origin="/events", name="事件 / 按键"))),
        bp.TimeSeriesView(origin="/joints", name="J1–J6 · rad · 状态为实际采样点"),
        bp.TimeSeriesView(origin="/quality", name="同步差 / ms"),
        row_shares=[4, 3, 1])))
    rr.log("/info", rr.TextDocument(description), static=True)
    for joint in JOINTS:
        rr.log(f"/joints/{joint}/state", rr.SeriesPoints(names=[joint+" · state"], marker_sizes=3), static=True)
        if labels:
            rr.log(f"/joints/{joint}/action", rr.SeriesLines(names=[joint+" · target"]), static=True)
    return final, pending


def finish(paths, info):
    rr.disconnect()
    final, pending = paths
    # 与 SW-EXT-SETUP-001 共用原版 Rerun CLI 校验文件，不打开图形窗口。
    cli = Path(sys.executable).with_name("rerun")
    for key in ("verify", "stats"):
        with final.with_suffix(f".{key}.log").open("w") as log:
            subprocess.run([str(cli), "rrd", key, str(pending)], stdout=log,
                           stderr=subprocess.STDOUT, timeout=180, check=True)
    pending.replace(final)
    info.update(file=str(final), sha256=sha(final), bytes=final.stat().st_size,
                rrd_verify=True, **LOCK)
    write(final.with_suffix(".json"), info)
    print(info, flush=True)


def historical(folder):
    frames, states = records(folder / "frames.jsonl"), records(folder / "states.jsonl")
    meta = read(folder / "session.json")
    if meta["action_adapter"] != "LOCKED" or meta["task"] != TASK:
        raise ValueError("历史会话异常")
    paths = start(folder.name, f"{TASK}\n{folder.name} · CAMERA CLOCK\n"
                  "实拍缩略图 / 原始六轴反馈（g 线值）\n目标动作缺失 · 禁止训练\n"
                  "按键由手机录屏估计，误差约 1 s。画面结束后不延用末帧。", False)
    rx = np.array([f["host_rx_ns"] for f in frames])
    cam = np.array([f["camera"]["monotonic_ns"] for f in frames])
    seconds = (cam - cam[0]) / NS
    if np.any(np.diff(rx) <= 0) or np.any(np.diff(cam) <= 0):
        raise ValueError("时钟不单调")
    with (folder / "frames.mjpg").open("rb") as src:
        for i, row in enumerate(frames):
            # 全帧保留原始时间和编号，显示图下采样为 480×270，原片留在原目录。
            image = cv2.imdecode(np.frombuffer(jpeg(src, row), np.uint8), cv2.IMREAD_REDUCED_COLOR_4)
            if image is None or image.shape[:2] != (270, 480):
                raise ValueError(f"原图无法解码 {i}")
            ok, jpg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 76])
            if not ok:
                raise ValueError(f"缩略图错误 {i}")
            at(seconds[i])
            rr.log("/camera/front", rr.EncodedImage(contents=jpg.tobytes(), media_type="image/jpeg"))
            rr.log("/source/frame", rr.Scalars(row["camera"]["sample_sequence"]))
            if row["skipped_before"]:
                rr.log("/quality/camera_gap_ms", rr.Scalars(1000 * (seconds[i] - seconds[i-1])))
    at(seconds[-1] + .001)
    rr.log("/camera", rr.Clear(recursive=True))
    overlay("连续记录结束，后续没有同步的实拍和关节", seconds[-1])
    errors = []
    for i, state in enumerate(states):
        ns = state["received_monotonic_ns"]
        # 仅变换时钟坐标，不对关节和动作数值插值。两种时钟的走速不同。
        t = np.interp(ns, rx, seconds)
        diff = (rx[np.argmin(np.abs(rx-ns))] - ns) / 1e6
        errors.append(abs(diff))
        at(t)
        points("state", state["positions_rad"])
        rr.log("/quality/rgb_minus_state_rx_ms", rr.Scalars(diff))
        if abs(diff) > 50:
            overlay(f"反馈 {i} 与最近图像相差 {diff:+.1f} ms，配对无效", t)
    keys = 0
    if folder == DEMO:
        presses = read(folder / "review/button-analysis.json")
        anchor = datetime.fromisoformat("2026-12-17T" + presses["alignment"]["estimated_origin_kst"])
        offset = anchor.replace(tzinfo=timezone(timedelta(hours=9))).timestamp() - frames[0]["camera"]["wall_ns"]/NS
        for event in presses["presses"]:
            t = offset + event["t0"]
            at(t)
            overlay(f"≈ #{event['no']} {event['key']} · {event['name']} / {event['segment']}", t)
            keys += 1
        for sample in read(folder / "review/model-comparison.json")["samples"]:
            t = np.interp(states[sample["sample_index"]]["received_monotonic_ns"], rx, seconds)
            at(t)
            overlay("SmolVLA 预测 " + sample["id"] + " · 非下发目标", t)
    finish(paths, dict(source=folder.name, frames=len(frames), states=len(states), actions=0,
                       clock="camera monotonic + host receive bridge", paired_50ms=int((np.array(errors) <= 50).sum()),
                       phone_events_approximate=keys, camera_end=float(seconds[-1]), training_eligible=False))


def dataset(folder, ep):
    """从已通过独立读回的 LeRobot v3 视频和 Parquet 中回放单条示范。"""
    from verify import decode_episode, rows_in, dataset_hashes
    folder = inside(folder, PROJECT/"datasets")
    verified=read(folder.parent/"verified.json")
    if not verified["passed"] or verified["hashes"]!=dataset_hashes(folder.parent):
        raise ValueError("数据集复核未通过")
    manifest = read(folder/"provenance.json")
    if manifest["id"]!=ID or not 0<=ep<len(manifest["episodes"]):
        raise ValueError("需要已验收回合")
    metadata=next(r for r in rows_in(folder/"meta/episodes") if r["episode_index"]==ep)
    info = read(folder / "meta/info.json")
    frames = [r for r in rows_in(folder/"data") if r["episode_index"]==ep]
    entry = manifest["episodes"][ep]
    if len(frames) != entry["frames"] or not frames:
        raise ValueError("回合不完整")
    name = f"{folder.parent.name}-{folder.name}-ep{ep:04}"
    labels = manifest["kind"]
    paths = start(name, f"{labels} / {entry['episode']}\n{TASK}\n"
                  "J6 为张开角 π−g。反馈与目标分别显示。\n仅作离线检查。", True)
    timing=read(folder/"timing"/(entry["episode"]+".json"))["timeline"]
    for i,(row,(_,img),measured) in enumerate(zip(frames,decode_episode(folder,info,metadata),timing,strict=True)):
        t = row["timestamp"]
        if row["frame_index"] != i or abs(t - i/info["fps"]) >= 0.0001:
            raise ValueError("帧序或时基异常")
        t=(measured["decision_host_ns"]-timing[0]["decision_host_ns"])/NS
        at(t)
        rr.log("/camera/front", rr.Image(img).compress(jpeg_quality=88))
        points("state", row[STATE])
        points("action", row["action"])
        for key in ("state_age_ms", "action_delay_ms", "camera_age_ms", "delta_ms"):
            rr.log("/quality/"+key, rr.Scalars(measured[key]))
    raw=Path(entry["source"])
    intents=records(raw/"intent.jsonl")
    clock=read(folder/"timing"/(entry["episode"]+".json"))["clock"]["phone"]
    for intent in intents:
        phone_ns=intent["phone_ns"]
        host_ns=clock["device_anchor_ns"]+clock["offset_at_anchor_ns"]+(phone_ns-clock["device_anchor_ns"])*clock["slope"]
        t=(host_ns-timing[0]["decision_host_ns"])/NS
        at(t)
        overlay(f"手机 {intent['event']} J{intent['axis']}", t)
    for stage, idx in entry["markers"].items():
        t = (timing[idx]["decision_host_ns"]-timing[0]["decision_host_ns"])/NS
        at(t)
        overlay(stage, t)
    finish(paths, dict(source=str(folder), episode=ep, kind=labels, frames=len(frames),
                       states=len(frames), actions=len(frames), fps=info["fps"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--episode", type=int, default=0)
    parser.add_argument("--history", choices=["all", "main", "second"], default="all")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    if args.dataset:
        dataset(args.dataset, args.episode)
    else:
        for folder in {"all": [DEMO, SECOND], "main": [DEMO], "second": [SECOND]}[args.history]:
            historical(folder)
