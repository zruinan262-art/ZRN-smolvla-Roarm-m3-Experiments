"""002 · Rerun 观测、三维轨迹和时间偏差。沿用 001 写入和独立 CLI 核验，目标数必须为零。"""
from m2 import *
from replay import rr,bp,at,points,overlay,finish
from rrd_check import count
import numpy as np
import cv2

def main():
    cv2.setNumThreads(1)
    doc=read(OUT/"drag.json")
    data=read(OUT/"drag-timeline.json")
    frames=data["points"]
    n=doc["paired_frames"]
    check(data["episode"]==doc["episode"] and n==len(frames) and data["kind"]==doc["kind"]==K
          and doc["actual_targets"]==0 and not doc["training_eligible"],"OBS_ONLY")
    folder=inside(P/doc["relative_path"],P/"raw"/K/"drag")
    check(sha(folder/"COMMITTED.json")==doc["manifest_sha256"],"DIGEST")
    for name in ("frames.mjpg","frames.jsonl","virtual_feedback.jsonl"):
        check(sha(folder/name)==read(folder/"COMMITTED.json")[name],"RAW_CHANGED")
    rows=records(folder/"frames.jsonl")
    feedback=records(folder/"virtual_feedback.jsonl")
    dest=OUT/"replay/drag.rrd"
    if not dest.exists():
        temp=dest.with_suffix(".building.rrd")
        check(not temp.exists(),"INCOMPLETE_RRD")
        rr.init("M3S 002 Drag SYNTHETIC_TEST",recording_id=ID+"-"+doc["episode"],spawn=False,strict=True)
        rr.save(temp,default_blueprint=bp.Blueprint(bp.Vertical(
          bp.Horizontal(bp.Spatial2DView(origin="/camera",name="合成前视 · SYNTHETIC_TEST"),
                        bp.Spatial3DView(origin="/scene",name="轨迹与臂形 · 暂用模型 · m")),
          bp.TimeSeriesView(origin="/joints",name="J1–J6 · 仅反馈 / rad · 无发送"),
          bp.Horizontal(bp.TimeSeriesView(origin="/quality",name="图像与状态偏差 / ms"),
                        bp.TimeSeriesView(origin="/rate",name="模拟采样频率 / Hz"),
                        bp.TextLogView(origin="/events",name="场景注释")),row_shares=[5,3,2])))
        rr.log("/scene",rr.ViewCoordinates.RIGHT_HAND_Z_UP,static=True)
        xyz=np.array([x["skeleton_mm"][-1] for x in frames])*.001
        rr.log("/scene/path",rr.LineStrips3D([xyz],colors=[[20,170,155]],radii=.0019),static=True)
        rr.log("/scene/basket",rr.Points3D([np.array(data["basket_mm"])*.001],colors=[50,150,204],radii=.015),static=True)
        for j,key in enumerate(JOINTS):
            rr.log("/joints/"+key+"/state",rr.SeriesPoints(names=["J%d · 模拟反馈"%(j+1)],marker_sizes=2),static=True)
        with (folder/"frames.mjpg").open("rb") as src:
            for i,(r,img,q) in enumerate(zip(frames,rows,feedback,strict=True)):
                check(i==q["read"]==r["i"]==img["capture"] and r["q"]==q["state_rad"],"PAIR_ORDER")
                at(r["t"])
                image=cv2.imdecode(np.frombuffer(jpeg(src,img),np.uint8),cv2.IMREAD_REDUCED_COLOR_2)[2:529,400:944]
                cv2.putText(image,K,(10,28),cv2.FONT_HERSHEY_DUPLEX,.62,(70,53,24),1,cv2.LINE_AA)
                rr.log("/camera/front",rr.Image(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).compress(jpeg_quality=85))
                points("state",r["q"])
                rr.log("/scene/arm",rr.LineStrips3D([np.asarray(r["skeleton_mm"])*.001],colors=[[68,114,213]],radii=.005))
                rr.log("/scene/ball",rr.Points3D([np.array(r["ball_mm"])*.001],colors=[240,52,38],radii=.022))
                rr.log("/quality/skew_ms",rr.Scalars(r["skew_ms"]))
                if i:
                    rr.log("/rate/feedback_hz",rr.Scalars(r["hz"]))
                    rr.log("/rate/camera_hz",rr.Scalars(r["cam_hz"]))
                if i==0 or frames[i-1]["phase"]!=r["phase"]:
                    overlay("合成场景 · "+data["names"][r["phase"]],r["t"])
        finish((dest,temp),dict(id=ID,kind=K,source=doc["episode"],frames=n,states=n,actions=0,
               fps=data["fps"],training_eligible=False,real_feedback_hz="NOT_VERIFIED"))
    if not dest.with_suffix(".readback.json").is_file():
        count(dest)
    evidence=read(dest.with_suffix(".readback.json"))
    check(evidence["counts"]["/quality/skew_ms"]==n and evidence["counts"]["/rate/feedback_hz"]==n-1
          and evidence["counts"]["/rate/camera_hz"]==n-1 and
          not any("/action" in k for k in evidence["counts"]),"RRD_CHANNELS")
    print("PASS drag RRD",n,"frames / no actions")

if __name__=="__main__":
    main()
