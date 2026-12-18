"""仅为软件验收生成显式 SYNTHETIC_TEST。无设备、无网络、无训练入口。"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import uuid

import cv2
import numpy as np

from common import PROJECT, RUN, OUT, NAMES, NS, TASK, write, digest, inside
from protocol import STREAMS, STAGES, SYN, TX, processor
from intake import seal_raw, review, safe_id


def metadata(example,run,fps):
    n=6*fps
    anchors={}
    for k,offset in (("windows",3*NS),("controller",8*NS),("phone",12*NS)):
        anchors[k]=[[t+offset,t-300_000,t+300_000] for t in (NS,5*NS,9*NS)]
    return dict(kind=SYN,schema="m3s.capture.v1",episode=f"test-{run}-{example}",session=f"s-{run}-{example}",
                family=f"unique-{example}",run_id=run,utc=datetime.now(timezone.utc).isoformat(),
                fps=fps,clock="WSL_HOST_MONOTONIC",anchors=anchors,task=TASK,basket="physical_left",robot="RoArm-M3-S",
                camera="CAM-001",processor=processor(),ball_position=f"fixture-{example}",lighting="SYNTHETIC",
                camera_settings={"resolution":[1920,1080],"source":SYN},order=NAMES,
                outcome="SUCCESS",failure="",interruptions=[],interventions=[],status="CLOSED",
                markers=dict(zip(STAGES,[0,fps,round(fps*1.55),2*fps,round(fps*2.6),round(fps*3.2),
                                           round(fps*3.65),round(fps*4.25),round(fps*4.8),n-1])),
                state_domain="wire_rad",action_source=TX,
                review=dict(target_visible=True,lift_confirmed=True,left_retained=True,clear=True))


def synthetic_packet(example,i,fps,pos=0):
    # 非真实传感器图。条纹、圆形、颜色块和时钟码用来检测通道颠倒、乱序和重复帧。
    img=np.zeros((1080,1920,3),np.uint8)
    img[:]=(60+example*10,94,58)
    for k in range(8):
        x=820+130*k
        cv2.rectangle(img,(x,18),(x+110,710),(180,85,38) if (k+example)%2 else (70,172,200),-1)
    cv2.circle(img,(990+int(560*(i/(6*fps))),500+example*55),105,(15,35,250),-1)
    cv2.putText(img,"SYNTHETIC TEST",(856,845),cv2.FONT_HERSHEY_SIMPLEX,3.0,(255,255,255),5)
    cv2.putText(img,f"#{example}  {i:04}",(860,997),cv2.FONT_HERSHEY_SIMPLEX,2.8,(83,215,255),6)
    ok,data=cv2.imencode(".jpg",img,[cv2.IMWRITE_JPEG_QUALITY,84])
    if not ok:
        raise RuntimeError("SYNTHETIC_JPEG")
    buf=data.tobytes()
    t=2*NS+round(i*NS/fps)
    # 对齐测试有刻意加入的三种时钟偏移。状态独立生成，不能由操作标签复制。
    frame=dict(kind=SYN,seq=i,host_rx_ns=t-8_000_000,camera=dict(stream_id=f"cam-{example}",
               monotonic_ns=t+3*NS-16_000_000,wall_ns=1797500000000000000+t,sample_sequence=i),
               sha256=digest(buf),offset=pos,length=len(buf))
    s=i/fps
    def wave(dt):
        u=np.clip((dt-1)/3.7,0,1)
        return math.sin(float(u)*math.pi)
    def grip(dt):
        return .96-.7*float(np.clip((dt-1.55)/(.42 if fps==10 else .35),0,1))+.7*float(np.clip((dt-3.65)/(.42 if fps==10 else .35),0,1))
    u=wave(s-.1)
    q=[.08*example+.26*u,.18*u,1.64-.15*u,.19*u,-.09*u,math.pi-(grip(s-.1)-.025)]
    state=dict(kind=SYN,seq=i,controller_ns=t+8*NS-12_000_000,received_monotonic_ns=t-6_000_000,
               positions_rad=q,overcurrent=False,overtemperature=False,voltage_alarm=0,fresh_axes=[True]*6)
    v=wave(s)
    g=round((math.pi-grip(s))*4096/(2*math.pi))
    counts=[2048-50*example-round(166*v),2047+round(120*v),2047-round(120*v),
            2094-round(99*v),2048+round(122*v),2048+round(57*v),g]
    sent=t+8*NS+3_000_000
    tx=dict(kind=SYN,seq=i,source=TX,decision_ns=t+8*NS,sent_ns=sent,host_rx_ns=t+8_000_000,
            intent_seq=i,ids=list(range(11,18)),write_complete=True,bounded_seq=i,
            bounded_counts=list(counts),sent_counts=counts,ack="UNCONFIRMED")
    intent=dict(kind=SYN,seq=i,phone_ns=t+12*NS-25_000_000,event="hold" if i else "down",
                axis=6,direction=1 if s<2 else -1)
    return buf,dict(frames=frame,states=state,targets=tx,intent=intent)


def generate(example,run,fps=20):
    meta=metadata(example,run,fps)
    root=inside(PROJECT/"raw"/SYN/safe_id(run)/meta["episode"],PROJECT/"raw"/SYN)
    root.mkdir(parents=True)
    streams={name:[] for name in STREAMS}
    with (root/"frames.mjpg").open("xb") as f:
        for i in range(6*fps):
            buf,packet=synthetic_packet(example,i,fps,f.tell())
            f.write(buf)
            for name in STREAMS:
                streams[name].append(packet[name])
    meta["initial_wire_rad"]=streams["states"][0]["positions_rad"]
    for name,rows in streams.items():
        with (root/(name+".jsonl")).open("x") as dest:
            for row in rows:
                dest.write(json.dumps(row,allow_nan=False)+"\n")
    write(root/"session.json",meta)
    seal_raw(root)
    return root


def make_set(run,fps=20):
    cv2.setNumThreads(1)
    # 两个样本放入同一分区才能验证原生动作块末端的 padding 没有串到下一回合。
    plan={"kind":SYN,"id":safe_id(run),"entries":[]}
    for example,split in enumerate(["train","train","validation","test"]):
        root=generate(example,run,fps)
        result=review(root)
        print(root.name,result.get("reason","PASS"),flush=True)
        if not result["passed"]:
            raise ValueError(result)
        plan["entries"].append(dict(split=split,path=str(root)))
    path=PROJECT/"raw"/SYN/run/"plan.json"
    write(path,plan)
    print(path)
    return path


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--id",default="fixture-"+uuid.uuid4().hex[:10])
    p.add_argument("--fps",type=int,choices=[10,20],default=20)
    a=p.parse_args()
    make_set(a.id,a.fps)
