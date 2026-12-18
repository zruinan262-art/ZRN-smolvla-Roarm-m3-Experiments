"""100 个物理时间段，固定标记所有空缺。同槽首次读回原则，不重复使用帧或应答。"""
from joint import (COUNT,MS,PERIOD,require,REAL,SYN,ID,RESTRICT,hz,show_point)
import math

def choose(k,start,end,candidates,state):
    """每一时段优先使用应答后首幅图像。无可用应答或图像时，原样保留缺失。"""
    t0=start+k*PERIOD
    center=t0+PERIOD//2
    frames=[a for a in candidates if t0<=a["camera_ns"]<min(end,t0+PERIOD)]
    good=(state is not None and state["slot"]==k and
          t0<=state["tx_ns"]<=state["rx_ns"]<min(end,t0+PERIOD))
    eligible=[a for a in frames if good and 0<=a["camera_ns"]-state["rx_ns"]<=50*MS]
    chosen=eligible[0] if eligible else min(frames,key=lambda f:abs(f["camera_ns"]-center),default=None)
    gap=(chosen["camera_ns"]-state["rx_ns"])/MS if eligible else None
    status=("NOT_OBSERVED" if t0>=end else "MISSING_CAMERA" if not chosen else
            "NO_RESPONSE" if state is None else "OUTSIDE_SLOT" if not good else
            "OUTSIDE_50MS" if gap is None else "HOST_PAIR")
    return dict(slot=k,center_ns=center,camera=chosen,host_gap_ms=gap,
                camera_grid_ms=None if not chosen else (chosen["camera_ns"]-center)/MS,
                status=status,paired_index=state["index"] if eligible else None)

def slots(log,frames):
    if log["start_ns"] is None:
        return []
    start,end=log["start_ns"],log["stop_ns"]
    requests={r["slot"]:r for r in log["requests"] if r["slot"] is not None}
    states={k:r["decoded"] for k,r in requests.items() if r["valid"]}
    require(len(set(x["seq"] for x in frames))==len(frames),"DUPLICATE_IMAGE")
    require(all(a["seq"]<b["seq"] and a["camera_ns"]<b["camera_ns"] for a,b in zip(frames,frames[1:])),"IMAGE_ORDER")
    result=[]
    for k in range(COUNT):
        r=requests.get(k)
        s=choose(k,start,end,frames,states.get(k))
        f=s["camera"]
        result.append(dict(id=ID,kind=log["kind"],clock=log["clock"],**s,
           image=f'images/{k:04}.jpg' if f else None,roi=f'roi/{k:04}.jpg' if f else None,
           request_index=None if not r else r["index"],tx_ns=None if not r else r["tx_ns"],
           rx_ns=None if not r else r["rx_ns"],state=states.get(k) if s["paired_index"] is not None else None,
           action=None,**RESTRICT))
    return result

def point(s,model,rate,lag):
    p=show_point(s,model,rate,lag)
    return {k:p[k] for k in ("q","skeleton_mm","xyz_mm","volts","torque","loads","wire_rad",
                             "rx_ns","rx_hz","arrival_ms","action","index","slot","latency_ms")}

class Buffer:
    """短窗口仅暂存原生 JPEG 与时间戳。关闭串口后集中落盘，避免磁盘抖动阻塞查询线程。"""
    def __init__(self,trial):
        self.run=trial
        self.frames=[]
        self.raw={}
        self.next=0
        self.matched=0
        self.selected=0
        self.last_gap=None

    def step(self,meta,jpeg):
        a=self.run
        t=meta["camera_ns"]
        if a.start is None or t<a.start:
            return None
        end=a.stop if a.stop is not None else a.start+COUNT*PERIOD
        if t<end:
            require(len(self.frames)<400 and len(jpeg)==meta["n"],"IMAGE_LIMIT")
            self.frames.append(meta)
            self.raw[meta["seq"]]=jpeg
        upto=min(COUNT,(t-a.start)//PERIOD)
        if self.next>=upto:
            return None
        # 只向界面发布已经选定的同帧图像，空槽不发布旧值。
        shown=None
        with a.lock:
            states={r["slot"]:r for r in a.burst}
        while self.next<upto:
            k=self.next
            self.next+=1
            s=choose(k,a.start,end,self.frames,states.get(k))
            if s["camera"] is None:
                continue
            self.selected+=1
            self.last_gap=s["host_gap_ms"]
            if self.last_gap is not None:
                self.matched+=1
            shown=(s["camera"],self.raw[s["camera"]["seq"]],states.get(k) if self.last_gap is not None else None,self.last_gap)
        return shown
