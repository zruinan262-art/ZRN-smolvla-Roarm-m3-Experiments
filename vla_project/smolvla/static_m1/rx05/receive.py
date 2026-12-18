"""RX05 的接收层。依赖注入接口由外部传入，模块本身没有打开设备的入口。"""
import threading
import time
import os
import json
from timeline import ID, REAL, CLOCK, SYN, PERIOD, COUNT, hz, show_point, need
import windows_rx as rx
import rx03_once as old
import rx04_once as last


class Stamp:
    """记录 RX02 listen 使用的同一单调时钟。UTC 只作追溯，禁止用于跨流配对。"""
    def __init__(self,now=time.monotonic_ns,wall=time.time_ns):
        self.now,self.wall=now,wall
        self.last=None

    def __call__(self):
        self.last=self.now()
        return self.last

    def anchor(self):
        before=self.now()
        utc=self.wall()
        after=self.now()
        return dict(mono_ns=(before+after)//2,utc_ns=utc,half_span_ns=(after-before+1)//2)


class Link:
    def __init__(self,kind,clock,model=None):
        need(kind in (REAL,SYN),"KIND")
        self.kind=kind
        self.domain=CLOCK if kind==REAL else "MOCK_NS"
        self.clock=clock
        self.model=model
        self.lock=threading.RLock()
        self.start=self.stop=self.port_t0=None
        self.phase="PREFLIGHT"
        self.fault=None
        self.states=[]
        self.anchors=[]
        self.attempts=self.closes=self.saved=0
        self.done=threading.Event()
        self.cancel=threading.Event()

    def begin(self):
        with self.lock:
            need(self.start is None and self.clock.last is not None,"DUPLICATE_START")
            # listen 完成 DCB 校验并开始计时后的首个队列检查。
            self.start=self.clock.last
            self.phase="LISTEN"

    def halt(self,reason=None):
        with self.lock:
            if self.start is not None and self.stop is None:
                self.stop=min(self.clock.now(),self.start+COUNT*PERIOD)
            if reason and not self.fault:
                self.fault=reason
            self.phase="FAULT" if self.fault else "CLOSING"

    def receive(self,rows):
        if not rows:
            return
        anchor=self.clock.anchor()
        with self.lock:
            for r in rows:
                stamp=r["rx_ns"]
                if self.states:
                    prev=self.states[-1]
                    if stamp==prev["rx_ns"]:
                        prev["coalesced"]=True
                entry=dict(r,kind=self.kind,clock=self.domain,
                           utc_ns=anchor["utc_ns"]+stamp-anchor["mono_ns"],
                           anchor_half_span_ns=anchor["half_span_ns"])
                if self.states and max(abs(x-y) for x,y in zip(prev["q"],entry["q"]))>.2:
                    raise RuntimeError("STATIC_JUMP")
                if entry["volts"] is not None and not 7 <= entry["volts"] <= 12.6:
                    raise RuntimeError("CHECK_RATED_SUPPLY")
                self.states.append(entry)

    def status(self):
        with self.lock:
            rows=list(self.states)
            return dict(phase=self.phase,reason=self.fault,packets=len(rows),attempts=self.attempts,
                        closes=self.closes,packet_hz=hz([s["rx_ns"] for s in rows]),saved=self.saved)

    def point(self,ts):
        # 仅用于实时显示。正式逐槽报告另作一对一复核。不会使用晚于图像的反馈。
        with self.lock:
            if self.phase!="LISTEN" or self.fault or self.start is None or ts<self.start:
                return None
            row=next((s for s in reversed(self.states) if s["rx_ns"]<=ts),None)
            if not row or row["coalesced"] or ts-row["rx_ns"]>50_000_000:
                return None
            snapshot=dict(row)
            rate=self.status()["packet_hz"]
        return show_point(snapshot,self.model,rate,(ts-row["rx_ns"])/1e6)


class Receiver(old.Once):
    """复用 RX03 的被动报文处理，RX04 的越限证据和 RX02 的强制关闭。"""
    def __init__(self,dev,folder,link,ready):
        super().__init__(last.Probe(dev),folder,False)
        self.link=link
        self.ready=ready

    def inventory(self):
        row=super().inventory()
        if not self.attempts:
            self.ready()
        return row

    def open_rx(self):
        need(self.eligible and self.link.attempts==self.attempts==0,"ONE_OPEN_ONLY")
        self.eligible=False
        self.link.port_t0=self.link.clock.last
        self.ready()
        with (self.folder/"attempt.json").open("x",encoding="utf8") as f:
            json.dump(dict(id=ID,kind=self.link.kind,utc=rx.utc(),access="GENERIC_READ",
                           limit=1,tx=0,reconnect=False),f)
            f.flush()
            os.fsync(f.fileno())
        self.ready()
        self.link.anchors.append(self.link.clock.anchor())
        self.link.attempts=self.attempts=1
        return self.device.open_rx()

    def queues(self,h):
        if self.link.cancel.is_set():
            raise RuntimeError("OBSERVATION_CANCELLED")
        if self.device.mode and self.link.start is None:
            self.link.begin()
        if self.link.start is not None:
            self.ready()
        return super().queues(h)

    def read(self,h):
        n=len(self.data.rows)
        # 两种来源均经过同一套 RX03 解析器。虚拟时钟只在单元测试里注入。
        b=super().read(h)
        if self.data.reason:
            self.link.halt(self.data.reason)
        elif len(self.data.rows)>n:
            try:
                self.link.receive(self.data.rows[n:])
            except RuntimeError as exc:
                self.link.halt(str(exc))
                self.data.reason=str(exc)
        return b

    def close(self,h):
        # 先切断新样本，再释放唯一句柄。停止用户程序不具备机械制动能力。
        try:
            self.link.halt(self.data.reason)
        finally:
            super().close(h)
            self.link.closes=self.closes
        self.link.anchors.append(self.link.clock.anchor())
        self.link.phase="FAULT" if self.link.fault else "CLOSED"


def run_passive(dev,folder,link,ready,*,wait=None):
    w=Receiver(dev,folder,link,ready)
    args=dict(now=link.clock,pause=(wait if wait else lambda delay:time.sleep(min(.001,delay))))
    try:
        record=rx.listen(w,1,**args)
        record["receiver_id"],record["id"]=record["id"],ID
        if w.data.reason and w.data.reason not in record["faults"]:
            record["faults"].append(w.data.reason)
        if record["faults"]:
            link.halt(record["faults"][0])
        if link.start is not None:
            ref=link.port_t0+round(record["receive_start_ms"]*1e6)
            record["first_queue_offset_ns"]=link.start-ref
        record.update(kind=link.kind,clock=link.domain,begin_ns=link.start,end_ns=link.stop,
                      anchors=link.anchors,reads=w.calls,block_times_ns=w.receipts,reported_t1051=w.reported,
                      feedback=w.data.summary(),fragment=w.device.witness.record,gate=link.status(),
                      application_commands=0,training_labels=0,reconnect_allowed=False,
                      serial_attempts=link.attempts,successful_closes=link.closes)
        return record,bytes(w.device.normal),w.device.fragment
    finally:
        link.done.set()
