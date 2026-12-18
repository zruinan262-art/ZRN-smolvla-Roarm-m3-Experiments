"""复用 001 的 Rerun 时间轴、关节序列及独立 CLI 回读。画面和曲线明确标注仿真来源。"""
from m2 import *
import sys
import replay as old
from replay import at, points, overlay, finish, rr, bp
from rrd_check import count
import cv2
import numpy as np

SHADOW=__name__=="__main__" and sys.argv[1:]==["shadow_rrd"]
TARGET=OUT/"replay"/("shadow.rrd" if SHADOW else "demo.rrd")
if SHADOW:
    proof=read(OUT/"shadow.json")
    check(proof["origin"]=="MEMORY_ONLY" and proof["kind"]==K and proof["training_eligible"] is False
        and proof["actual_device_transmissions"]==0 and proof["phone_events"]==0,"MOCK_ONLY")
    DS=subpath(P/"datasets"/K,proof["version"])
    EP=subpath(RAW,proof["episode"])
    check(sha(DS/"verified.json")==proof["verification_sha256"] and not (DS/"REJECTED.json").exists(),
          "SHADOW_UNVERIFIED")


def record():
    from verify import rows_in,dataset_hashes
    check(read(DS/"verified.json")["hashes"]==dataset_hashes(DS) and read(OUT/"dataset.json")["ready"] is False,
          "BAD_DATASET")
    parent=TARGET.parent
    parent.mkdir(exist_ok=True)
    pending=TARGET.with_suffix(".building.rrd")
    check(not pending.exists() and not TARGET.exists(),"EXISTING_RRD")
    rows=sorted(rows_in(DS/"train/data"),key=lambda x:x["index"])
    times=read(DS/"train/timing"/(EP.name+".json"))["timeline"]
    frames=records(EP/"frames.jsonl")
    intents=records(EP/("reference.jsonl" if SHADOW else "operator.jsonl"))
    status=read(OUT/"demo.json")
    if SHADOW:
        status["events"]=proof["events"]
        drag=read(OUT/"drag.json")
        check(proof["reference_episode"]==drag["episode"],"REFERENCE_SOURCE")
        q_ref=records(inside(P/drag["relative_path"],P/"raw"/K/"drag")/"virtual_feedback.jsonl")
        check(len(q_ref)==len(rows),"REFERENCE_COUNT")
    rr.init("M3S 002 · SYNTHETIC_TEST",recording_id=ID+"-"+RUN+("-shadow" if SHADOW else ""),spawn=False,strict=True)
    rr.save(pending,default_blueprint=bp.Blueprint(bp.Vertical(
      bp.Horizontal(bp.Spatial2DView(origin="/camera",name="虚拟前视 · SYNTHETIC_TEST"),
         bp.Vertical(bp.TextDocumentView(origin="/info",name="来源与边界"),
                     bp.TextLogView(origin="/events",name="阶段和模拟输入"))),
      bp.TimeSeriesView(origin="/joints",name="六轴 · 状态点 / 内存写入线 · rad"),
      bp.Horizontal(bp.TimeSeriesView(origin="/gripper",name="J6 · 开度"),
         bp.TimeSeriesView(origin="/timing",name="同步偏差与时延 · ms"),
         bp.TimeSeriesView(origin="/rate",name="模拟采样 · Hz")),row_shares=[5,3,2])))
    rr.log("/info",rr.TextDocument("SYNTHETIC_TEST / M3S-SMOL-TRAIN-002\n"+TASK+
           "\n仅离线仿真。实际发送 0 次，实机反馈 NOT_VERIFIED。夹爪值随张开增大。"),static=True)
    for j,key in enumerate(JOINTS):
        rr.log("/joints/"+key+"/state",rr.SeriesPoints(names=["J%d · 模拟反馈"%(j+1)],marker_sizes=2),static=True)
        rr.log("/joints/"+key+"/action",rr.SeriesLines(names=["J%d · 模拟写入"%(j+1)]),static=True)
    with (EP/"frames.mjpg").open("rb") as f:
        for i,(row,t,frame,op) in enumerate(zip(rows,times,frames,intents,strict=True)):
            check(i==row["index"]==t["k"]==op["seq"]==frame["seq"],"REPLAY_ORDER")
            s=(t["decision_host_ns"]-times[0]["decision_host_ns"])/NS
            at(s)
            img=cv2.imdecode(np.frombuffer(jpeg(f,frame),np.uint8),cv2.IMREAD_REDUCED_COLOR_2)
            img=img[2:529,400:944]
            cv2.putText(img,K,(13,29),cv2.FONT_HERSHEY_DUPLEX,.66,(68,60,39),1,cv2.LINE_AA)
            rr.log("/camera/front",rr.Image(cv2.cvtColor(img,cv2.COLOR_BGR2RGB)).compress(jpeg_quality=89))
            points("state",row[STATE]);points("action",row["action"])
            for role,key in [("state",STATE),("written","action")]:
                rr.log("/gripper/"+role,rr.Scalars(row[key][5]))
            for key in ("delta_ms","action_delay_ms","state_age_ms","camera_age_ms","uncertainty_ms"):
                rr.log("/timing/"+key,rr.Scalars(t[key]))
            rr.log("/receipts/mock_confirmed",rr.Scalars(int(t["ack"]=="CONFIRMED")))
            if i:
                for key in ("camera_ns","state_device_ns","sent_host_ns"):
                    rr.log("/rate/"+key,rr.Scalars(NS/(t[key]-times[i-1][key])))
            if SHADOW:
                check(op["role"]=="REFERENCE_ONLY" and op["source"]==proof["reference_episode"] and
                      op["sample"]==i and t["source"]=="MEMORY_ONLY","SHADOW_LINEAGE")
                rr.log("/gripper/reference",rr.Scalars(q_ref[i]["state_rad"][5]))
                rr.log("/quality/max_error_rad",rr.Scalars(float(np.max(abs(np.subtract(row["action"],row[STATE]))))))
            elif op["event"]!="hold":
                overlay("模拟意图 J%d · %s · %+d"%(op["axis"],op["event"],op["direction"]),s)
    for key,index in status["markers"].items():
        s=index/status["fps"]
        at(s)
        overlay(status["phase_names"][key],s)
    for key,index in status["events"].items():
        s=index/status["fps"]
        at(s)
        overlay("场景代理 "+key,s)
    finish((TARGET,pending),dict(id=ID,kind=K,source=str(DS),frames=len(rows),states=len(rows),
                        actions=len(rows),fps=status["fps"],training_eligible=False,real_feedback_hz="NOT_VERIFIED"))


def readback():
    check(not TARGET.with_suffix(".readback.json").exists(),"REUSE_READBACK")
    count(TARGET)
    evidence=read(TARGET.with_suffix(".readback.json"))
    n=read(OUT/"demo.json")["frames"]
    for k in ("/gripper/state","/gripper/written","/timing/delta_ms","/receipts/mock_confirmed",
              "/rate/camera_ns","/rate/state_device_ns","/rate/sent_host_ns"):
        check(evidence["counts"][k]==n-int(k.startswith("/rate/")),"INCOMPLETE_SERIES "+k)
    if SHADOW:
        check(evidence["counts"]["/gripper/reference"]==n and evidence["counts"]["/quality/max_error_rad"]==n,
              "SHADOW_REFERENCE_MISSING")
    print("RRD verified",len(evidence["counts"]))


if __name__=="__main__":
    check(len(sys.argv)==2 and sys.argv[1] in ("rrd","rrd_read","shadow_rrd"),"OFFLINE_RRD_ONLY")
    if SHADOW:
        if not TARGET.is_file():
            record()
        readback()
    else:
        (record if sys.argv[1]=="rrd" else readback)()
