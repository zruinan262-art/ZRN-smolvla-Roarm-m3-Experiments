"""002 · 单臂拖动的纯观测通道。开始与停止只管日志，不调驱动、不改变扭矩。"""
from __future__ import annotations

from m2 import *
from sdk_io import parse_wire, read_curve, REV
from session_store import LogWriter, INDEX, LIVE, check_session
from protocol import Clock, CFG, processor, six
from sampling import evaluate_feedback, stats
from scene import limits
from math import isfinite
import numpy as np
import io

UNLABELED="ACTION_LABEL_UNAVAILABLE"
MODE="DRAG_OBSERVE_ONLY"
ANNOTATIONS=("HIDDEN","VISIBLE","GRIP_MARK","RELEASE_MARK","FAIL")
LABELS={"HIDDEN":"遮挡开始","VISIBLE":"遮挡结束","GRIP_MARK":"合爪意图","RELEASE_MARK":"松爪意图","FAIL":"人工判失败"}


def header():
    """只允许已封存合成输入的观测子集。禁止把对照轨迹的目标、回执读入拖动回合。"""
    proof=read(OUT/"demo.json")
    plan=read(RAW/"plan.json")
    check(proof["kind"]==K==plan["kind"] and plan["id"]==RUN and not plan["training_eligible"]
          and proof["plan_sha256"]==sha(RAW/"plan.json") and plan["auxiliary_sha256"]==sha(EP/"mock_integrity.json"),
          "SOURCE_CHANGED")
    extra=read(EP/"mock_integrity.json")
    check(extra["COMMITTED.json"]==sha(EP/"COMMITTED.json") and extra["sensors.jsonl"]==sha(EP/"sensors.jsonl"),
          "SENSOR_SOURCE_CHANGED")
    manifest=read(EP/"COMMITTED.json")
    check(all(sha(EP/x)==manifest[x] for x in ["session.json","states.jsonl","frames.jsonl"]),"FRAME_SOURCE_CHANGED")
    session=read(EP/"session.json")
    check(session["kind"]==K and session["time_model"]=="SYNTHETIC_VIRTUAL_HOST" and
          session["processor"]==processor() and session["fps"]==proof["fps"]==20,"INCOMPATIBLE_SOURCE")
    return proof,session,manifest


class VirtualSource:
    """同步的虚拟前视和反馈。读取一次原始 MJPEG；网页看同一序号的派生视频。"""
    def __init__(self):
        proof,meta,manifest=header()
        self.fps=meta["fps"]
        self.n=proof["frames"]
        self.anchors={k:meta["anchors"][k] for k in ("windows","controller")}
        self.cam=Clock.fit(self.anchors["windows"])
        self.ctrl=Clock.fit(self.anchors["controller"])
        self.frames=records(EP/"frames.jsonl")
        self.states=records(EP/"states.jsonl")
        self.samples=records(EP/"sensors.jsonl")
        self.images=(EP/"frames.mjpg").read_bytes()
        check(digest(self.images)==manifest["frames.mjpg"] and
              len(self.samples)==len(self.states)==len(self.frames)==self.n,"LENGTH_OR_IMAGE_HASH")
        self.manifest_sha256=sha(EP/"COMMITTED.json")
        self.begin=self.samples[0]["decision_ns"]
        self.proc=meta["processor"]

    def sample(self,i):
        frame,state,s=self.frames[i],self.states[i],self.samples[i]
        check(i==frame["seq"]==state["seq"]==s["sequence"]==frame["camera"]["sample_sequence"]
              and frame["kind"]==state["kind"]==s["kind"]==K and state["source"]=="VIRTUAL_ENCODERS"
              and frame["camera"]["stream_id"]=="virtual-front" and s["msg"]=="mock_sample","SOURCE_ID")
        check(self.begin+i*(NS//self.fps)==s["decision_ns"] and
              state["controller_ns"]==s["axis_ns"][0] and state["received_monotonic_ns"]==s["host_rx_ns"]
              and state["fresh_axes"]==s["axis_ok"] and not state["overcurrent"] and not state["overtemperature"]
              and not state["voltage_alarm"] and s["alarm"] is False,"ABNORMAL_SAMPLE")
        t=self.cam.map(frame["camera"]["monotonic_ns"])
        check(t==s["camera_host_ns"] and t<=frame["host_rx_ns"]<=s["decision_ns"] and
              abs(self.cam.bound_ns-s["camera_bound_ns"])<1,"CAMERA_TIME")
        raw=state["positions_rad"].copy()
        q=parse_wire(raw)
        check(np.max(np.abs(six(s["state_rad"])-q))<1e-12,"FEEDBACK_MISMATCH")
        # 白名单复制，不接收 action / targets 字段。六轴映射不做插值。
        r={k:(s[k].copy() if isinstance(s[k],list) else s[k]) for k in ("msg","sequence","axis_seq","axis_ns","axis_ok","alarm","host_rx_ns",
                              "decision_ns","camera_host_ns","camera_bound_ns")}
        r.update(read=i,sample_ns=self.ctrl.map(state["controller_ns"]),state_rad=q,wire_rad=raw)
        img=dict(camera=frame["camera"].copy(),host_rx_ns=frame["host_rx_ns"])
        img.update(capture=i,sample_ns=t,ready_ns=frame["host_rx_ns"])
        a,b=frame["offset"],frame["length"]
        data=self.images[a:a+b]
        check(len(data)==b and digest(data)==frame["sha256"],"IMAGE_CHANGED")
        return r,img,data


class Capture:
    """单生产者。调用方串行提供已同步观测或操作员注记，耗时磁盘读回由独立线程处理。"""
    def __init__(self,source,pace="PACED_VIRTUAL"):
        self.source=source
        self.count=0
        self.flags=[]
        self.hidden=False
        self.failure=False
        self.closed=False
        self.episode=next_id("drag")
        self.start_ns=time.monotonic_ns()
        self.log=LogWriter(dict(**FLAGS,id=ID,episode=self.episode,mode=MODE,eligible=False,
            started_utc=utc(),start_ns=self.start_ns,command_lease_ns=0,pace=pace,run=RUN,
            action_label=UNLABELED,source="VIRTUAL_ENCODERS",clock="SYNTHETIC_VIRTUAL_HOST_NS",
            input_digest=source.manifest_sha256,processor=source.proc,order=NAMES,unit="rad",sdk_revision=REV,
            frames_available=source.n,fps=source.fps,torque_requests=0,replay_allowed=False,
            task=TASK,manual_drag_physics="NOT_SIMULATED",occlusion_detection="MANUAL_MARKS_ONLY"),
            capacity=max(240,2*source.n+32) if pace=="VIRTUAL_FAST" else 240)
        self._log("clock",dict(anchors=source.anchors,virtual_origin_ns=source.begin,host_start_ns=self.start_ns))
        self.event("START")

    def _log(self,*args):
        check(self.log.log(*args),"LOG_CLOSED_OR_FULL")

    def event(self,code,displayed=None):
        index=max(0,self.count-1) if displayed is None else displayed
        item=dict(event=code,host_ns=time.monotonic_ns(),frame=index,observed_frames=self.count,
                  virtual_ns=self.source.begin+index*(NS//self.source.fps))
        self._log("events",item)
        self.flags.append(item)

    def mark(self,code,displayed=None):
        check(not self.closed and self.count>0 and code in ANNOTATIONS,"MARK_NOT_AVAILABLE")
        if displayed is not None:
            check(type(displayed) is int and max(self.flags[-1]['frame'],self.count-10)<=displayed<self.count,
                  'STALE_DISPLAY')
        if code in ("HIDDEN","VISIBLE"):
            check((code=="HIDDEN")!=self.hidden,"OCCLUSION_ORDER")
            self.hidden=not self.hidden
        if code=="FAIL":
            self.failure=True
        self.event(code,displayed)

    def record(self):
        check(not self.closed and self.count<self.source.n,"CAPTURE_END")
        r,img,data=self.source.sample(self.count)
        r["ingest_host_ns"]=time.monotonic_ns()
        self._log("virtual_feedback",r)
        self._log("frames",img,data)
        self.count+=1

    def close(self,reason):
        if self.closed:
            return
        self.closed=True
        outcome=("FAILED" if self.failure else "FULL" if reason=="SOURCE_END" and self.count==self.source.n
                 else "PARTIAL" if reason=="STOP" else "INTERRUPTED")
        try:
            self.event("END")
        finally:
            self.log.finish(outcome,reason,time.monotonic_ns())

    def finish(self):
        check(self.closed,"STILL_RECORDING")
        self.log.thread.join()
        check(self.log.result and not self.log.error,self.log.error or "NOT_COMMITTED")
        return inspect_drag(self.log.path,self.log.result)


def review_marks(events,total):
    masked=[]
    active=None
    failed=False
    last=-1
    for e in events:
        code=e["event"]
        i=e["frame"]
        check(type(i) is int and last<=i<max(total,1) and code in (*ANNOTATIONS,"START","END"),"EVENT_POSITION")
        last=i
        if code=="HIDDEN":
            check(active is None,"OCCLUSION_ORDER")
            active=i
        if code=="VISIBLE":
            check(active is not None,"OCCLUSION_ORDER")
            masked.append([active,i])  # 边缘帧也需人工复查
            active=None
        failed=failed or code=="FAIL"
    if active is not None:
        masked.append([active,total-1])
    return dict(masked_inclusive=masked,open_interval=active is not None,manual_failure=failed,
                hand_visibility="REVIEW_REQUIRED" if masked else "UNASSESSED",automatic_hand_detection=False)


def test_bounds(rows,ctrl):
    old=None
    issues=[]
    bounds=limits()
    for i,r in enumerate(rows):
        q=six(r["state_rad"])
        check(i==r["read"]==r["sequence"] and np.max(np.abs(q-parse_wire(r["wire_rad"])))<1e-12
              and r["sample_ns"]==ctrl.map(r["axis_ns"][0]),"SDK_RECHECK")
        if any(x<lo or x>hi for x,(lo,hi) in zip(q,bounds)):
            issues.append([i,"URDF_LIMIT"])
        if old is not None and max(abs(q-old))>CFG["max_jump_rad"]:
            issues.append([i,"JUMP"])
        if abs(r['wire_rad'][4]-np.pi)<1e-5 and abs(r['wire_rad'][5])<1e-5:
            issues.append([i,"HISTORICAL_J5_J6_SIGNATURE"])
        old=q
    return issues


def inspect_drag(path,result=None):
    """回读已封存行、图像时间与六轴，独立报告技术完整性、人工标记和训练禁用原因。"""
    result=check_session(path) if result is None else result
    meta=read(path/"episode.json")
    check(meta["mode"]==MODE and meta["sdk_revision"]==REV and meta["processor"]==processor()
          and meta["source"]=="VIRTUAL_ENCODERS" and result["manifest_sha256"]==sha(path/"COMMITTED.json"),
          "DRAG_SCOPE")
    fb=records(path/"virtual_feedback.jsonl")
    frames=records(path/"frames.jsonl")
    events=records(path/"events.jsonl")
    clocks=records(path/"clock.jsonl")
    check(len(clocks)==1 and events[0]["event"]=="START" and events[-1]["event"]=="END","CAPTURE_EDGES")
    anchors=clocks[0]["anchors"]
    cam,ctrl=Clock.fit(anchors["windows"]),Clock.fit(anchors["controller"])
    n=len(fb)
    check(n==len(frames) and n<=meta["frames_available"],"PAIR_COUNT")
    for i,(f,r) in enumerate(zip(frames,fb,strict=True)):
        check(f["capture"]==f["camera"]["sample_sequence"]==i and
              f["sample_ns"]==r["camera_host_ns"]==cam.map(f["camera"]["monotonic_ns"])
              and f["sample_ns"]<=f["ready_ns"]<=r["decision_ns"] and
              abs(cam.bound_ns-r["camera_bound_ns"])<1 and
              r["decision_ns"]==clocks[0]["virtual_origin_ns"]+i*(NS//meta["fps"]),"FRAME_PAIR")
    marks=review_marks(events,n)
    faults=test_bounds(fb,ctrl)
    timing=evaluate_feedback(fb,anchors["controller"],meta["fps"],n) if n>=2 else None
    issues=[]
    if not timing or not timing["uniform_usable"]:
        issues.append("FRESHNESS_OR_TIMING")
    if faults:
        issues.append("AXIS_REVIEW")
    if meta["outcome"]!="FULL" or n!=meta["frames_available"]:
        issues.append("INCOMPLETE_OR_FAILED")
    if marks["masked_inclusive"]:
        issues.append("OCCLUSION_REVIEW")
    if marks["manual_failure"]:
        issues.append("OPERATOR_FAIL")
    h=round(meta["fps"]*CFG["pre_post_seconds"])
    if n<=2*h or any(np.ptp(np.array([s["state_rad"] for s in rows]),axis=0).max()>1e-9
                      for rows in (fb[:h],fb[-h:])):
        issues.append("REST_WINDOWS_UNCONFIRMED")
    # 派生 SDK JSON 严格保留其“读返回后的墙钟”语义。以同一仿真墙钟锚定，不倒推发送。
    ds=inside(P/"derived"/K/"drag"/path.name,P)
    src=None
    if n>=2:
        offset=frames[0]["camera"]["wall_ns"]-frames[0]["sample_ns"]
        check(all(f["camera"]["wall_ns"]-f["sample_ns"]==offset for f in frames),"WALL_CLOCK_JUMP")
        curve=read_curve([dict(timestamped=(offset+r["host_rx_ns"])/NS,radians=r["state_rad"]) for r in fb])
        dest=ds/"SYNTHETIC_TEST.sdk-observations.json"
        if not dest.exists():
            fresh(dest,curve)
        loaded=read_curve(read(dest))
        check(loaded==curve,"SDK_ROUNDTRIP")
        src=dict(path=str(dest.relative_to(P)),sha256=sha(dest),records=n,reader="sdk_io.read_curve",
                 format="timestamped + radians",domain="sdk_open_rad",clock="virtual wall at read return",
                 max_error_rad=0,per_axis_and_camera_proof_in_sdk_format=False)
    jit=[(b["ingest_host_ns"]-a["ingest_host_ns"])/MS for a,b in zip(fb,fb[1:])]
    out=dict(**result,id=ID+"/DRAG-B",action_label=UNLABELED,training_eligible=False,ready=False,
             arm_motion_allowed=False,axis_issues=faults[:20],issues=issues,paired_frames=n,
             observation_check="REVIEW" if issues else "PASS_SYNTHETIC_ONLY",timing=timing,
             annotations=marks,mode=MODE,sdk_export=src,host_pacing=meta["pace"],
             host_ingest_interval_ms=stats(jit),host_rate_is_not_device_rate=True,
             actual_targets=0,real_replay_accuracy="NOT_VERIFIED")
    target=INDEX/(path.name+".quality.json")
    if not target.exists():
        fresh(target,out)
    check(out==read(target),"QUALITY_MISMATCH")
    return out
