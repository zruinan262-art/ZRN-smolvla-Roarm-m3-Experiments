"""封存的虚拟串口分块 + 既有 URDF 渲染。没有实例化原生串口或读取相机。"""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import tempfile
import sys
import json
import numpy as np
import cv2
from timeline import (VLA, BASE, M1, HERE, SITE, SYN, CHECK, RX04, sha, need, read, put, create, Model, Frames, PERIOD, check_config)
from receive import Link, Stamp, run_passive, old
from dashboard import live
from archive import deliver, readback, jpeg
from test_rx04 import Fake
sys.path.extend([str(VLA/"smolvla/teach_mock"),str(VLA/"smolvla/offline_prep"),str(VLA/"smolvla/scripts")])
import camera_mock as model
from scene import URDF,WORKSPACE

RAW=BASE/"raw/SYNTHETIC_TEST/mock-20261217T113539Z/pty-async-10"
EPOCH=1_800_000_000_000_000_000
START=40_000_000_000


def geometry():
    need(sha(URDF)=="3578be7e560fca5ec33b8d52bb0465ac29dd512369154d3616d26cc81ee10bb9","URDF")
    return dict(nodes=list(model.NODES),chain=[[a,b,m.tolist(),move] for a,b,m,move in model.chain()],
                urdf_sha256=sha(URDF),support_sha256=sha(WORKSPACE),calibrated=False,display_only=True)


def blocks():
    for name,digest in read(RAW/"COMMITTED.json").items():
        need(sha(RAW/name)==digest,"FIXTURE")
    raw=(RAW/"response.bin").read_bytes()
    source=[json.loads(t) for t in (RAW/"chunks.jsonl").read_text().splitlines()]
    first=source[0]["host_rx_ns"]
    result=[]
    for c in source:
        need(c["kind"]==SYN,"MIXED")
        t=START+25_000_000+c["host_rx_ns"]-first
        a=c["offset"]
        result.append((t,raw[a:a+c["length"]]))
    return result


class Tape(Fake):
    def __init__(self,chunks):
        super().__init__()
        self.time=START
        self.events=list(reversed(chunks))
    def read(self,h):
        if self.events and self.events[-1][0]<=self.time:
            return self.events.pop()[1]
        return b""
    def wait(self,delay):
        end=self.time+int(delay*1e9)
        if self.events:
            end=min(end,self.events[-1][0])
        self.time=min(end,START+10_000_000_000)


def mock_run(target,dev,ready=lambda:None):
    sim=SimpleNamespace(monotonic_ns=lambda:dev.time)
    link=Link(SYN,Stamp(sim.monotonic_ns,lambda:EPOCH+dev.time-START),Model(geometry()))
    with patch.object(old,"time",sim):
        result=run_passive(dev,target,link,ready,wait=dev.wait)
    return link,result


def build():
    check_config()
    folder=Path(tempfile.mkdtemp(prefix="SYNTHETIC_TEST-",dir=SITE/"offline"))
    print(folder,flush=True)
    (folder/"frames").mkdir()
    chain=geometry()
    view=Model(chain)
    link,(rec,normal,extra)=mock_run(folder,Tape(blocks()))
    need(rec["full_window"] and rec["closed"] and not rec["faults"] and not extra and len(link.states)==100
         and normal==(RAW/"response.bin").read_bytes(),"STREAM")
    need([s["rx_ns"] for s in link.states]==[t for t,b in blocks() if b.endswith(b"\n")],"TIMESTAMPS")
    cam=model.SimulatorCamera(512)
    ball=model.reference_ball()
    # 真实视觉输入沿用原始 1920×1080 画面。演练只使用合成源，完整保留图像宽高比。
    def commit(k,row,idx):
        s=link.states[idx]
        need(np.allclose(view.fk(s["q"])["hand_tcp"][:3,3],model.tcp(s["q"])),"MODEL")
        virtual=cam.frame(s["q"],ball,k)
        image=cam.base.copy()
        image[4:1059,696:1751]=cv2.resize(virtual,(1055,1055))
        jpeg.publish(folder/"frames"/f"{k:04}.jpgbox",image,**row,slot=k,session=folder.name)
    grid=Frames(SYN,"MOCK_NS",link.start,commit)
    for k in range(100):
        # 300 个虚拟读帧时刻。包含四个超过 15 ms 的槽，验证界面不会隐藏偏差。
        deviation=17 if k in (11,24,65,88) else round(11*np.sin(k*.32))
        for j,offset in enumerate((11,50+deviation,87)):
            t=START+k*PERIOD+offset*1_000_000
            grid.add(k,(3*k+j+1,t-4_000_000,t,EPOCH+t-START))
    deliver(folder,rec,grid,link.states,chain)
    summary=readback(folder,build=True)
    need(summary["arrival_pairs"]==100 and summary["verified_pairs"]==0 and summary["grid_outliers"]==4,
         "SIMULATION")
    put(folder/"readback.json",summary)
    create(folder/"live-template.html.txt",live())
    print(json.dumps(summary),flush=True)


if __name__=="__main__":
    build()
