"""001.2 一回合独立质检。错误样本原地保留，另写拒收索引，禁止无声修复。"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from datetime import datetime
import json
from pathlib import Path
import re

import numpy as np

from audit import limits
from common import ID, NAMES, NS, OUT, PROJECT, TASK, LOCK, read, records, write, inside, sha, jpeg, digest
from protocol import Clock, require, Reject, decode_tx, physical, rgb, processor, STREAMS, STAGES, SOURCES, CFG, TX, REAL, SYN

RAW_FILES = ["session.json", "frames.mjpg"] + [name+".jsonl" for name in STREAMS]


def raw_names(root):
    return RAW_FILES+(["marks.jsonl"] if (root/"marks.jsonl").exists() else [])


def seal_raw(root):
    # COMMITTED 是完整落盘标记，后续复核仍要逐项对照哈希、序号和事件。
    marker=root/"COMMITTED.json"
    require(not marker.exists(), "ALREADY_SEALED")
    write(marker, {k:sha(root/k) for k in raw_names(root)})


def safe_id(name):
    require(isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9_-]{1,96}",name), "BAD_ID")
    return name


def check_meta(meta, folder):
    require(meta["kind"]!=REAL or (meta["action_adapter"]=="LOCKED" and meta["actuator_commands"]==0 and
            (folder/"marks.jsonl").is_file()),"RAW_MARKERS_OR_LOCK")
    require(meta["schema"]=="m3s.capture.v1" and meta["kind"] in (REAL,SYN), "WRONG_SCHEMA")
    require(meta["episode"]==safe_id(folder.name) and safe_id(meta["run_id"]) and safe_id(meta["session"])
            and safe_id(meta["family"]), "NO_GROUP")
    require(datetime.fromisoformat(meta["utc"]).utcoffset().total_seconds()==0, "UTC_REQUIRED")
    require(meta["task"]==TASK and meta["basket"]=="physical_left" and
            meta["robot"]=="RoArm-M3-S" and meta["order"]==NAMES, "TASK_OR_AXES")
    require(meta["clock"]=="WSL_HOST_MONOTONIC" and meta["camera"]=="CAM-001" and
            meta["processor"]==processor(), "CLOCK_OR_PROFILE")
    require(meta["lighting"] and meta["ball_position"] and meta["camera_settings"] and
            meta["camera_settings"]["resolution"]==[1920,1080], "MISSING_CONTEXT")
    require(meta["status"]=="CLOSED" and not meta["interruptions"], "DISCONTINUITY")
    require(meta["outcome"]=="SUCCESS" and not meta["failure"] and not meta["interventions"],"NOT_MANUAL_SUCCESS")
    require(meta["review"]["target_visible"] is True and meta["review"]["lift_confirmed"] is True and
            meta["review"]["left_retained"] is True and meta["review"]["clear"] is True, "VISUAL_REVIEW")
    require(meta["fps"] in CFG["fps_options"], "UNTESTED_RATE")
    require(meta["action_source"]==TX and meta["state_domain"]=="wire_rad", "ACTION_LABEL_UNAVAILABLE")
    require(meta["kind"]==SYN or (meta["calibration"]["profile_sha256"]==processor()["profile_sha256"]
            and all(meta["calibration"][k] is True for k in
            ("verified_tx_semantics","six_axes_verified","clock_verified","rate_frozen","onsite_reviewed"))),
            "FIELD_CALIBRATION_PENDING")
    return meta["fps"]


def check_sequence(rows, time_field, label):
    require(rows, "MISSING_"+label)
    require(all(type(r["seq"]) is int and type(r[time_field]) is int for r in rows), "BAD_SEQUENCE")
    require(all(b["seq"]==a["seq"]+1 and b[time_field]>a[time_field] for a,b in zip(rows,rows[1:])),
            label+"_GAP_OR_ORDER")


def align(meta, streams, clocks, fps):
    frames, states, targets, intent = [streams[k] for k in STREAMS]
    require(targets, "ACTION_LABEL_UNAVAILABLE")
    check_sequence(frames,"host_rx_ns","IMAGE")
    check_sequence(states,"received_monotonic_ns","STATE")
    check_sequence(targets,"decision_ns","TARGET")
    check_sequence(intent,"phone_ns","INTENT")
    require(all(x["kind"]==meta["kind"] for rows in streams.values() for x in rows), "MIXED_PROVENANCE")
    require(len({f["sha256"] for f in frames})==len(frames), "DUPLICATE_IMAGE_REVIEW")
    require(all(x["camera"]["stream_id"]==frames[0]["camera"]["stream_id"] and
                x["camera"]["sample_sequence"]==x["seq"] for x in frames), "RECONNECTED_CAMERA")
    require(all(b["camera"]["monotonic_ns"]>a["camera"]["monotonic_ns"] for a,b in zip(frames,frames[1:])),
            "CAMERA_ORDER")
    require(all(not s["overcurrent"] and not s["overtemperature"] and type(s["voltage_alarm"]) is int
                and s["voltage_alarm"]==0 and s["fresh_axes"]==[True]*6 for s in states), "ALARM_OR_STALE_AXIS")
    markers = meta["markers"]
    require(all(k in markers and type(markers[k]) is int for k in STAGES), "MISSING_PHASE")
    marks=[markers[k] for k in STAGES]
    require(marks[0]==0 and marks[-1]==len(targets)-1 and np.all(np.diff(marks)>0), "PHASE_ORDER")
    require(min(markers["approach"],markers["end"]-markers["clear"])>=fps*CFG["pre_post_seconds"],"PRE_POST")
    period=NS/fps
    cam,ctrl,phone = [clocks[k] for k in SOURCES]
    origins=[cam.map(f["camera"]["monotonic_ns"]) for f in frames]
    measured=[ctrl.map(s["controller_ns"]) for s in states]
    ft=[f["host_rx_ns"] for f in frames]
    st=[s["received_monotonic_ns"] for s in states]
    require(all(0<=b-a<=period*2 for a,b in zip(origins,ft)) and
            all(0<=b-a<=period*2 for a,b in zip(measured,st)), "NEGATIVE_OR_STALE_AGE")
    require(all(b>a for a,b in zip(measured,measured[1:])), "STATE_CLOCK_ORDER")
    for event in intent:
        require(event["event"] in ("down","up","hold") and event["axis"] in range(1,7) and
                event["direction"] in (-1,0,1), "UNTRUSTED_INTENT")
        phone.map(event["phone_ns"])
    require(all(0<=e["seq"] for e in intent),"INTENT_ORDER")
    intent_ids={e["seq"]:phone.map(e["phone_ns"]) for e in intent}
    timeline=[]
    labels=[]
    feedback=[]
    first=ctrl.map(targets[0]["decision_ns"])
    max_gap = period*CFG["grid_tolerance_fraction"]
    for k,tx in enumerate(targets):
        dec,send = ctrl.map(tx["decision_ns"]),ctrl.map(tx["sent_ns"])
        require(abs(dec-first-k*period)<=max_gap and
                (k==0 or send>timeline[-1]["sent_host_ns"]), "NONUNIFORM_GRID")
        require(0<=send-dec<=CFG["max_tx_delay_fraction"]*period and
                send<=tx["host_rx_ns"] and tx["host_rx_ns"]-send<=2*period, "DISPATCH_DELAY")
        if tx["intent_seq"] is not None:
            require(tx["intent_seq"] in intent_ids and
                    intent_ids[tx["intent_seq"]]+phone.bound_ns<=dec-ctrl.bound_ns,"INTENT_ORDER")
        # 只有在最早可能决策时刻之前已经到达的最新帧才可用。窗口不够不会向前借用未来反馈。
        i=bisect_right(ft,dec-ctrl.bound_ns)-1
        j=bisect_right(st,dec-ctrl.bound_ns)-1
        require(i>=0 and j>=0, "NO_CAUSAL_INPUT")
        if k:
            require(i>timeline[-1]["image_index"] and j>timeline[-1]["state_index"], "REUSED_OBSERVATION")
        im_age,st_age = dec-origins[i],dec-measured[j]
        require(im_age+ctrl.bound_ns+cam.bound_ns<=period*CFG["max_age_fraction"] and
                st_age+2*ctrl.bound_ns<=period*CFG["max_age_fraction"], "STALE_INPUT")
        require(abs(im_age-st_age)+cam.bound_ns+ctrl.bound_ns<=period*CFG["max_pair_skew_fraction"],
                "STATE_IMAGE_SKEW")
        q=physical(states[j]["positions_rad"],meta["state_domain"])
        target=decode_tx(tx)
        labels.append(target)
        feedback.append(q)
        timeline.append(dict(k=k,image_index=i,state_index=j,frame_seq=frames[i]["seq"],state_seq=states[j]["seq"],
            tx_seq=tx["seq"],intent_seq=tx["intent_seq"],decision_host_ns=dec,sent_host_ns=send,ack=tx["ack"],
            camera_ns=frames[i]["camera"]["monotonic_ns"],state_device_ns=states[j]["controller_ns"],
            camera_rx_ns=ft[i],state_rx_ns=st[j],tx_device_ns=tx["sent_ns"],image_sha256=frames[i]["sha256"],
            camera_age_ms=im_age/1e6,state_age_ms=st_age/1e6,delta_ms=(st_age-im_age)/1e6,
            action_delay_ms=(send-dec)/1e6,uncertainty_ms=(cam.bound_ns+ctrl.bound_ns)/1e6))
    # 独立完整性检查还覆盖未被选中的多余反馈，防止坏值隐藏在网格之外。
    for state in states:
        physical(state["positions_rad"],meta["state_domain"])
    q,a=np.array(feedback),np.array(labels)
    lo,hi=limits()
    for mat in (q,a):
        require(not ((mat<lo)|(mat>hi)).any(),"OUT_OF_RANGE")
        require(float(np.max(abs(np.diff(mat,axis=0))))<=CFG["max_jump_rad"],"JOINT_JUMP")
    require(not np.allclose(q,a,atol=1e-6) and not np.allclose(q[1:],a[:-1],atol=1e-6), "STATE_AS_ACTION")
    require(np.allclose(meta["initial_wire_rad"],states[0]["positions_rad"]),"INITIAL_STATE")
    # 核实事件附近的动作方向，与人工确认共同判断。图像成功不能由数值自动推断。
    for key,sign in (("close",-1),("release",1)):
        i=markers[key]
        require((a[min(i+fps//2,len(a)-1),5]-a[max(i-2,0),5])*sign>.02, "GRIPPER_PHASE")
    require(np.ptp(q[:fps],axis=0).max()<.035 and np.ptp(q[-fps:],axis=0).max()<.035,"UNSTABLE_BOUNDARY")
    return dict(timeline=timeline,state=q.tolist(),action=a.tolist())


def inspect_episode(path):
    root = inside(path, PROJECT/"raw")
    meta=read(root/"session.json")
    if meta.get("kind")==SYN:
        require(root.is_relative_to(PROJECT/"raw"/SYN),"SYNTHETIC_LOCATION")
    else:
        require(root.is_relative_to(PROJECT/"raw"/REAL),"REAL_LOCATION")
    fps=check_meta(meta,root)
    require((root/"COMMITTED.json").is_file(),"NOT_SEALED")
    manifest=read(root/"COMMITTED.json")
    require(set(manifest)==set(raw_names(root)),"RAW_MANIFEST")
    for k in raw_names(root):
        require(not (root/k).is_symlink() and manifest[k]==sha(root/k),"FILE_INTEGRITY")
    clocks={key:Clock.fit(meta["anchors"][key]) for key in SOURCES}
    streams={k:records(root/(k+".jsonl")) for k in STREAMS}
    joined=align(meta,streams,clocks,fps)
    if meta["kind"]==REAL:
        require(meta["run_id"]==root.parent.name,"RUN_ID_MISMATCH")
        marks=records(root/"marks.jsonl")
        require(marks and marks[0]["event"]=="start" and marks[-1]["event"]=="end" and
                all(0<=r["k"]<len(joined["timeline"]) for r in marks) and
                all(a["host_ns"]<b["host_ns"] for a,b in zip(marks,marks[1:])),"RAW_MARKER_ORDER")
        actual={r["event"]:r["k"] for r in marks if r["event"] in STAGES}
        require(actual==meta["markers"],"RAW_MARKER_MISMATCH")
        waiting=False
        for mark in marks:
            if mark["event"] in ("wait_begin","wait_end"):
                require(waiting==(mark["event"]=="wait_end"),"WAIT_BOUNDARY")
                waiting=not waiting
        require(not waiting,"WAIT_BOUNDARY")
    size=0
    fingerprints=[]
    with (root/"frames.mjpg").open("rb") as f:
        for row in streams["frames"]:
            require(row["offset"]==size and row["length"]>0,"JPEG_INDEX")
            image=rgb(jpeg(f,row))
            size+=row["length"]
            # 全帧哈希用于精确去重。轻量灰度指纹只用于提示跨场次近重复。
            import cv2
            gray=cv2.resize(cv2.cvtColor(image,cv2.COLOR_RGB2GRAY),(9,8),interpolation=cv2.INTER_AREA)
            fingerprints.append(np.packbits(gray[:,1:]>gray[:,:-1]).tobytes().hex())
        require(not f.read(1),"TRAILING_IMAGE")
    return dict(**joined, meta=meta, root=str(root), manifest_sha256=sha(root/"COMMITTED.json"),
                frames=streams["frames"], fingerprints=fingerprints, clock={k:v.summary() for k,v in clocks.items()})


def split_guard(entries):
    """同一场次、同源衍生图及人工标记的近重复家族不能跨拆分。保守拦截重录。"""
    seen=set()
    group={}
    imgs={}
    for split,ep in entries:
        m=ep["meta"]
        require(split in ("train","validation","test"),"SPLIT")
        require(m["episode"] not in seen, "DUPLICATE_EPISODE")
        seen.add(m["episode"])
        for k in ("session","family"):
            tag=(k,m[k])
            require(group.setdefault(tag,split)==split,"CROSS_SPLIT_GROUP")
        for frame in ep["frames"]:
            h=frame["sha256"]
            require(imgs.setdefault(h,split)==split,"CROSS_SPLIT_FRAME")
    for i,(s,e) in enumerate(entries):
        for t,other in entries[:i]:
            if s==t:
                continue
            def sample(ep):
                f=ep["fingerprints"]
                return [int(f[n],16) for n in np.linspace(0,len(f)-1,16,dtype=int)]
            distances=[(x^y).bit_count() for x,y in zip(sample(e),sample(other))]
            same_motion=np.array(e["action"]).shape==np.array(other["action"]).shape and np.allclose(
                e["action"],other["action"],atol=.005)
            require(not (np.mean(distances)<=2 and same_motion), "NEAR_DUPLICATE_REVIEW")


MESSAGES={"DISCONTINUITY":"存在中断，禁止续接","VISUAL_REVIEW":"需人工复核目标可见、离桌、留筐与撤离",
          "MISSING_PHASE":"缺少必要阶段","PHASE_ORDER":"阶段索引不连续或顺序有误","PRE_POST":"任务前后静止核验不足",
          "NOT_MANUAL_SUCCESS":"本回合未确认为完整人工成功","NO_CAUSAL_INPUT":"首个决策前没有可用的图像与状态",
          "ACTION_LABEL_UNAVAILABLE":"缺少可追溯的真实六轴下发目标","STALE_INPUT":"图像或状态已过期",
          "FIELD_CALIBRATION_PENDING":"尚未完成现场标定","FILE_INTEGRITY":"原始文件哈希不匹配",
          "NONUNIFORM_GRID":"决策时间偏离录制网格","REUSED_OBSERVATION":"同一观测被多个周期重复使用",
          "JOINT_JUMP":"关节跳变超过试录门限","OUT_OF_RANGE":"超出当前关节范围，需复核坐标域",
          "GRIPPER_PHASE":"夹爪变化与闭合或释放标记不符","ALARM_OR_STALE_AXIS":"异常警报或轴反馈过期",
          "CLOCK_DRIFT":"时钟漂移过大","CLOCK_EXTRAPOLATION":"对时锚点未覆盖回合","CLOCK_UNCERTAIN":"时钟误差过大",
          "UNSTABLE_BOUNDARY":"起始或结束姿态变化过大","IMAGE_GAP_OR_ORDER":"图像缺失或乱序",
          "STATE_GAP_OR_ORDER":"反馈缺失或乱序","TARGET_GAP_OR_ORDER":"目标缺失或乱序",
          "DUPLICATE_IMAGE_REVIEW":"存在相同图像，需排查重发和静止原因","RECONNECTED_CAMERA":"相机发生重连或序号异常"}


def report_dir(path):
    # 真实回合的原始记录与报告按同一个编号一一对应，离线测试保留各自的验收 run_id。
    root=inside(path,PROJECT/"raw")
    if root.is_relative_to(PROJECT/"raw"/REAL):
        return inside(PROJECT/"reports"/safe_id(root.parent.name),PROJECT/"reports")
    return OUT


def review(path):
    path=inside(path,PROJECT/"raw")
    key=safe_id(path.name)
    try:
        ep=inspect_episode(path)
        meta=ep["meta"]
        info=dict(episode=key,raw=str(path),kind=meta["kind"],outcome=meta["outcome"],passed=True,
                  clock=ep["clock"],frames=len(ep["timeline"]),fps=meta["fps"],manifest_sha256=ep["manifest_sha256"],
                  unconfirmed=sum(t["ack"]=="UNCONFIRMED" for t in ep["timeline"]), **LOCK)
        directory="accepted" if meta["kind"]==REAL else SYN
    except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError,OverflowError) as err:
        info=dict(episode=key,raw=str(path),passed=False,reason=str(err) if isinstance(err,Reject) else
                  "INVALID_RAW_"+type(err).__name__,**LOCK)
        info["detail"]=MESSAGES.get(info["reason"],"回读异常，保留原件并复核")
        try:
            meta=read(path/"session.json")
            info.update(kind=meta.get("kind"),outcome=meta.get("outcome"),failure=meta.get("failure"),
                        missing_phases=[x for x in STAGES if x not in meta.get("markers",{})],
                        interruptions=meta.get("interruptions",[]))
        except (OSError,ValueError,AttributeError,TypeError):
            pass
        directory="quarantine"
    write(report_dir(path)/directory/(key+".json"),info)
    return info


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode",type=Path)
    args=parser.parse_args()
    info=review(args.episode)
    print(json.dumps(info,ensure_ascii=False,indent=2))
    raise SystemExit(0 if info["passed"] else 2)
