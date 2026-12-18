"""002 · 用一对同步虚拟传感器测试拖动归档。隔离目标对照，永远不把 q(t) 当 action。"""
from __future__ import annotations

import math
import numpy as np
from m2 import *
from camera_mock import fk,tcp,NODES
from scene import Geometry, MAX_SPEED, SPACING, report
from mock_axes import candidate,U,firmware_counts,wire
from drag import VirtualSource, Capture, LIVE, UNLABELED, MODE
from compare import metrics
from protocol import Clock
from sampling import stats


def run_capture():
    if (OUT/"drag.json").exists():
        return read(OUT/"drag.json")
    src=VirtualSource()
    writer=Capture(src,"VIRTUAL_FAST")
    try:
        for k in range(src.n):
            writer.record()
    finally:
        writer.close("SOURCE_END" if writer.count==src.n else "FAULT")
    out=writer.finish()
    check(out["observation_check"]=="PASS_SYNTHETIC_ONLY","OBSERVATION_AUDIT")
    fresh(OUT/"drag.json",out)
    return out


def sealed(result):
    check(result["kind"]==K and result["action_label"]==UNLABELED and result["mode"]==MODE and
          not result["training_eligible"] and result["actual_targets"]==0 and not result["issues"],"DRAG_CHECK")
    path=subpath(LIVE,result["episode"])
    check(sha(path/"COMMITTED.json")==result["manifest_sha256"],"MANIFEST_CHANGED")
    hashes=read(path/"COMMITTED.json")
    for f in ["virtual_feedback.jsonl","clock.jsonl","frames.jsonl","episode.json"]:
        check(hashes[f]==sha(path/f),"RAW_CHANGED")
    for k in ("real_writes","real_ack","real_feedback","mock_writes","mock_receipts","approved","computed"):
        check(result["counts"][k]==0 and (path/(k+".jsonl")).stat().st_size==0,"ACTION_IN_DRAG")
    rows=records(path/"virtual_feedback.jsonl")
    frames=records(path/"frames.jsonl")
    check(len(rows)==len(frames)==result["paired_frames"],"OBSERVATION_COUNT")
    return path,rows,frames


def geometry(rows):
    q=np.array([r["state_rad"] for r in rows])
    t=np.array([r["axis_ns"] for r in rows],dtype=np.int64)
    dt=np.diff(t,axis=0)/NS
    check(np.min(dt)>0,"TIME_ORDER")
    speed=np.diff(q,axis=0)/dt
    too_fast=np.flatnonzero(np.max(np.abs(speed),axis=1)>MAX_SPEED+1e-9)+1
    accel=np.diff(speed,axis=0)/((dt[:-1]+dt[1:])/2)
    samples=[q[0]]
    for a,b in zip(q,q[1:]):
        n=max(1,math.ceil(max(abs(a-b))/SPACING))
        samples.extend(a+(b-a)*i/n for i in range(1,n+1))
    failures=[]
    max_err=0
    with Geometry() as g:
        for j in range(0,len(samples),16):
            part=samples[j:j+16]
            for i,(r,x) in enumerate(zip(g.poses(part),part,strict=True)):
                if not (r["limits"] and r["workspace"]) or r["contacts"]:
                    failures.append(dict(point=j+i,**r))
                max_err=max(max_err,float(np.max(abs(tcp(x)-r["tcp_m"]))))
        count=g.count
    # 计数域仅做不可逆性分析，不写出目标文件。未校验实机零位、机械绕线和跟随能力。
    naive=np.zeros(6)
    corrected=0.
    for x in q:
        ticks=np.rint(x/U).astype(int).tolist()
        correct=candidate(ticks)
        corrected=max(corrected,float(max(abs(x-correct["canonical_rad"]))))
        b,s,mirror,e,w,r,h=firmware_counts(wire(x.tolist()))
        actual=[2048-b,s-2048,e-1024,w-2048,2048-r,2048-h]
        naive=np.maximum(naive,np.abs(np.subtract(actual,ticks)))
    check(count==len(samples) and max_err<1e-8,"FK_CHECK")
    return dict(scene=report(),samples=count,collision_or_bounds_count=len(failures),
        first_problems=failures[:3],tcp_moveit_abs_max_m=max_err,
        velocity_abs_peak_rad_s=np.max(abs(speed),axis=0).tolist(),
        acceleration_difference_peak_rad_s2=np.max(abs(accel),axis=0).tolist(),
        over_speed_steps=len(too_fast),first_speed_flags=too_fast[:16].tolist(),
        uncorrected_feedback_to_goal_max_ticks=naive.astype(int).tolist(),
        compensated_virtual_grid_max_rad=corrected,grid_rad=U,
        calibration="NOT_VERIFIED",review="REVIEW" if failures or len(too_fast) else "DIAGNOSTIC_CLEAR",
        replay_allowed=False,static_sampling_only=True,
        unmodelled=["real_M3S","human","hand","anti_drop_support","grasp_and_payload","servo_dynamics","braking"])


def proxy_study(rows):
    """唯一有对照标签的来源是早先的独立内存仿真。只输出误差汇总，不回填拖动动作。"""
    check(read(OUT/"dataset.json")["source"]=="MEMORY_ONLY","CONTROL_SOURCE")
    name="mock_writes.jsonl"
    check(read(EP/"mock_integrity.json")[name]==sha(EP/name),"REFERENCE_HASH")
    tx=records(EP/name)
    check(all(x["seq"]==r["sequence"]==k and x["real_tx"] is None and x["kind"]==K and
          x["transport"]=="MEMORY_ONLY" for k,(x,r) in enumerate(zip(tx,rows,strict=True))),"REFERENCE")
    reference=np.array([x["mock_target_rad"] for x in tx])
    feedback=np.array([r["state_rad"] for r in rows])
    n=len(rows)
    # 同一组模拟目标，额外施加一周期观测延迟，考察未来偏移的脆弱性。
    def compare(q,h):
        samples=n-h-1  # 统一比较两种时延时都可用的行，绝不复制最后一帧
        actual=reference[1:1+samples]
        predicted=q[1+h:1+h+samples]
        check(len(predicted)==samples,"PROXY_LENGTH")
        m=metrics(actual,predicted,np.arange(samples)/20)
        return dict(frames=samples,horizon_ms=h*50,macro_mae=m["macro_mae"],mae_rad=m["mae"],
                    max_error_rad=float(abs(predicted-actual).max()),j6_crossing=m["events"],
                    mismatched_frames=int((abs(predicted-actual).max(axis=1)>1e-9).sum()))
    # 第二组只比较有前驱的行，不允许填补缺失样本。
    groups=[dict(horizon_ms=k*50,original=compare(feedback,k),
                 extra_50ms=compare(np.vstack((np.full((1,6),np.nan),feedback[:-1])),k)) for k in (0,1,2,3,4)]
    return dict(**FLAGS,id=ID+"/DRAG-C",domain="FUTURE_STATE_PROXY_RESEARCH_ONLY",
          reference="SEPARATE_SYNTHETIC_MEMORY_ONLY",real_labels=0,pseudo_labels_exported=0,training_eligible=False,
          note="Extra latency changes alignment. No camera input from future frames. No horizon approved.",
          valid_offset_frames=[0,1,2,3,4],groups=groups)


def timeline(rows,frames,path):
    """只从拖动文件建六轴、前视、FK 轨迹和时间轴，球与阶段仅作已标注的合成场景注释。"""
    summary=read(OUT/"demo.json")
    world=records(EP/"world.jsonl")
    check(sha(EP/"world.jsonl")==read(EP/"mock_integrity.json")["world.jsonl"],"WORLD_CHANGED")
    clock=Clock.fit(records(path/"clock.jsonl")[0]["anchors"]["controller"])
    items=[]
    for i,(r,img,w) in enumerate(zip(rows,frames,world,strict=True)):
        q=r["state_rad"]
        check(i==r["read"]==img["capture"]==w["seq"] and w["kind"]==K and
              np.max(np.abs(np.subtract(q,w["state_rad"])))<1e-12,"WORLD_INDEX")
        matrices=fk(q)
        pts=[matrices[name][:3,3] for name in (*NODES,"hand_tcp")]
        check(max(abs(pts[-1]-w["tool_m"]))<1e-8,"WORLD_MODEL_MISMATCH")
        source=[clock.map(x) for x in r["axis_ns"]]
        skew=max(abs(t-img["sample_ns"]) for t in source)
        items.append(dict(i=i,t=i/summary["fps"],phase=w["phase"],q=q,
                   skeleton_mm=np.round(np.array(pts)*1000,4).tolist(),
                   ball_mm=np.round(np.asarray(w["ball_m"])*1000,4).tolist(),
                   skew_ms=round(skew/MS,5),age_ms=round((r["decision_ns"]-min(source))/MS,5),
                   hz=None if not i else round(NS/(r["sample_ns"]-rows[i-1]["sample_ns"]),4),
                   cam_hz=None if not i else round(NS/(img["sample_ns"]-frames[i-1]["sample_ns"]),4)))
    return dict(**FLAGS,episode=path.name,fps=summary["fps"],markers=summary["markers"],events=summary["events"],
                names=summary["phase_names"],basket_mm=np.round(np.asarray(world[0]["basket_m"])*1000,4).tolist(),
                points=items,action_label=UNLABELED,task=TASK)


def main():
    result=run_capture()
    path,rows,frames=sealed(result)
    if not (OUT/"motion-review.json").exists():
        review=geometry(rows)
        fresh(OUT/"motion-review.json",dict(**FLAGS,id=ID+"/DRAG-D",episode=path.name,**review))
        print("MoveIt",review["samples"],review["collision_or_bounds_count"],review["over_speed_steps"],
               review["uncorrected_feedback_to_goal_max_ticks"])
    if not (OUT/"proxy.json").exists():
        proxy=proxy_study(rows)
        fresh(OUT/"proxy.json",proxy)
        print("Proxy",[[x["horizon_ms"],x["original"]["mismatched_frames"],x["extra_50ms"]["mismatched_frames"]]
                        for x in proxy["groups"]])
    if not (OUT/"drag-timeline.json").exists():
        fresh(OUT/"drag-timeline.json",timeline(rows,frames,path))
    print(path,result["observation_check"],result["paired_frames"],"sent",result["actual_targets"])


if __name__=="__main__":
    main()
