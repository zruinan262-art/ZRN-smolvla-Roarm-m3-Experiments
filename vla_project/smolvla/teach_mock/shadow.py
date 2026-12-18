"""002 · 已审核的虚拟拖动轨迹 → 内存中的独立跟随实验。无实机入口，无手机输入。"""
from __future__ import annotations

from m2 import *
from drag_demo import sealed
from course import VirtualBall, SimulatorCamera, FPS, DELTA, SINK_OFFSET, anchors
from camera_mock import tcp
from scene import Geometry
from mock_axes import U, candidate, rad, evaluate, wire, MemorySink, response
from protocol import processor, TX, CFG, STAGES
from sampling import stats
import math
import numpy as np

SP=RAW/"shadow-drag-001"
SD=P/"datasets"/K/(RUN+"-shadow-v2")
PLAN=RAW/"plan-shadow-v2.json"
KEYS=("reference","computed","approved","mock_writes","mock_receipts","states","frames",
      "real_writes","real_ack","real_feedback")
FILES=["session.json","frames.mjpg",*(k+".jsonl" for k in KEYS)]


def reference():
    # 仅接受本次封存、已走过碰撞检查的 SYNTHETIC_TEST。无文件入参，不读取任何人工或历史实机轨迹。
    meta=read(OUT/"drag.json")
    path,rows,frames=sealed(meta)
    ctx=read(OUT/"motion-review.json")
    check(ctx["episode"]==meta["episode"] and ctx["kind"]==K and ctx["review"]=="DIAGNOSTIC_CLEAR" and
          ctx["replay_allowed"] is False and meta["outcome"]=="FULL" and meta["observation_check"]=="PASS_SYNTHETIC_ONLY"
          and meta["annotations"]["masked_inclusive"]==[] and meta["timing"]["uniform_usable"] is True
          and meta["timing"]["requested_hz"]==FPS==20,"REVIEW_REQUIRED")
    check(read(path/"episode.json")["input_digest"]==sha(EP/"COMMITTED.json") and
          all(r["kind"]==K and r["msg"]=="mock_sample" for r in rows),"VIRTUAL_ONLY")
    # 局部加权平均只作用于完整轨迹的参考路点。无缺帧填补、无视觉样本跨周期借用。
    x=np.array([r["state_rad"] for r in rows])
    check(np.isfinite(x).all() and np.max(abs(np.diff(x,axis=0)))<.005,"BAD_REFERENCE")
    y=x.copy()
    y[2:-2]=(x[:-4]+2*x[1:-3]+3*x[2:-2]+2*x[3:-1]+x[4:])/9
    ticks=np.rint(y/U).astype(int)
    check(np.abs(np.diff(ticks,axis=0)).max()<=3,"REFERENCE_SPEED")
    return meta,rows,ticks.tolist(),{f["sha256"] for f in frames}


def run():
    check(not SP.exists() and not PLAN.exists() and not SD.exists(),"NEW_SHADOW_REQUIRED")
    guard_free()
    result,src,plan,old_images=reference()
    n=len(plan)
    marks=read(OUT/"demo.json")["markers"]
    sync={k:v for k,v in anchors(n).items() if k in ("windows","controller")}
    log={key:[] for key in KEYS}
    cam=SimulatorCamera(828)
    ball=VirtualBall()
    sink=MemorySink()
    actual=rad(plan[0])
    previous=plan[0]
    SP.mkdir()
    with Geometry() as scene,(SP/"frames.mjpg").open("xb") as stream:
        for i,waypoint in enumerate(plan):
            if i%100==0:
                guard_free()
                print("SYNTHETIC_TEST",i,"/",n,flush=True)
            t=2*NS+i*DELTA
            # 新观测仅由上一条内存写入及一阶滞后生成。当前帧的候选不会影响其自身输入。
            actual=response(actual,rad(previous),1/FPS)
            q=[round(x/U)*U for x in actual]
            p=ball.update(q,i,1/FPS)
            data=cam.jpeg(q,p,i+4096)
            checksum=digest(data)
            check(checksum not in old_images,"BORROWED_CAMERA")
            c=t-21*MS+round(1.1*MS*math.cos(i*.22))
            b=t-16*MS+round(.8*MS*math.sin(i*.32))
            axes=[b+SINK_OFFSET+j*390000 for j in range(6)]
            frame=dict(kind=K,seq=i,offset=stream.tell(),length=len(data),sha256=checksum,host_rx_ns=c+9*MS,
                       camera=dict(stream_id="shadow-front",sample_sequence=i,monotonic_ns=c+3*NS))
            stream.write(data)
            log["frames"].append(frame)
            log["states"].append(dict(kind=K,seq=i,sequence=i,msg="mock_sample",axis_seq=[i]*6,
                       axis_ok=[True]*6,alarm=False,axis_ns=axes,controller_ns=axes[0],state_rad=q,
                       camera_host_ns=c,camera_bound_ns=250000,host_rx_ns=t-4*MS,decision_ns=t,positions_rad=wire(q)))
            log["reference"].append(dict(kind=K,seq=i,source=result["episode"],sample=i,role="REFERENCE_ONLY",
                         intended_ticks=waypoint))
            proposed=candidate(waypoint)
            log["computed"].append(dict(kind=K,seq=i,decided_ns=t,**proposed))
            approved=evaluate(scene,previous,waypoint,q,FPS)
            log["approved"].append(dict(kind=K,seq=i,checked_ns=t+2*MS,**approved))
            # 只有此处的内存写入收据能建立仿真 action。板端回执和真实发送始终为空。
            receipt=sink.commit(approved,i,t+4*MS,2*MS if i%19 else None)
            log["mock_receipts"].append({k:v for k,v in receipt.items() if "ack" in k or k in ("kind","seq")})
            log["mock_writes"].append({k:v for k,v in receipt.items() if "ack" not in k})
            v,s,mirror,e,w,r,g=receipt["sent_counts"]
            previous=[2048-v,s-2048,e-1024,w-2048,2048-r,2048-g]
        count=scene.count
        stream.flush()
        os.fsync(stream.fileno())
    check(sink.next==n and ball.mode=="IN_LEFT" and
          marks["close"]<ball.contact["grasp"]<marks["lift"]<ball.contact["off_table"]<marks["carry"]<
          marks["release"]<ball.contact["release"]<ball.contact["rest"]<marks["retained"],"FIXTURE_DID_NOT_COMPLETE")
    for k,rows in log.items():
        lines(SP/(k+".jsonl"),rows)
    meta=dict(**FLAGS,schema="m3s.shadow.v1",episode=SP.name,run_id=RUN,family="mock-ball-left",
           session="shadow-virtual",input_episode=result["episode"],input_sha256=result["manifest_sha256"],
           reviewed_sha256=sha(OUT/"motion-review.json"),clock="SYNTHETIC_VIRTUAL_HOST_NS",anchors=sync,
           markers=marks,synthetic_events=ball.contact,geometry_samples=count,scene_result=ball.mode,
           task=TASK,fps=FPS,processor=processor(),order=NAMES,action_source="MEMORY_ONLY",
           feedback_source="SEPARATE_VIRTUAL_ENCODERS",state_domain="wire_rad",intent_stream=None,
           physical_tracking_accuracy="NOT_VERIFIED",training_eligible=False)
    fresh(SP/"session.json",meta)
    fresh(SP/"COMMITTED.json",{k:sha(SP/k) for k in FILES})
    fresh(PLAN,dict(**FLAGS,id=SD.name,entries=[dict(split="train",path=str(SP))],
         committed_digest=sha(SP/"COMMITTED.json"),training_eligible=False))
    print("VIRTUAL MEMORY ONLY",n,count,ball.contact,flush=True)


if __name__=="__main__":
    run()
