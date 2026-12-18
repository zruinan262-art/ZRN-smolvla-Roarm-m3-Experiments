"""M2-UI-CONTROL-002 独立进程。一次只读静态观测，不使用 M1 的授权文件。"""
import threading,time,shutil,secrets
from record_m2 import MS,e,MODEL,require
from setup_mvp import joint,pair,port,CHECK,schedule_candidate,runfix
from reader import StreamTrial
import station_m2 as station

ID="M2-UI-CONTROL-002"
LIMIT=100
PERIOD=200*MS

class Observation(StreamTrial):
    def quiet_until(self,h,target):
        if self.start is not None:self.device.reader.target=target
        super().quiet_until(h,target)
    def exchange(self,h,slot,due):
        try:
            if slot is not None:
                require(self.now()-self.req[-1]["tx_ns"]>=180*MS,"SHORT_INTERVAL")
            super().exchange(h,slot,due)
            if not self.continuous:require(not self.receipt["skipped"],"DEADLINE")
        finally:self.device.reader.target=None

class DragObservation(Observation):
    def validate_state(self,item):
        joint.validate_domain(item)
        require(item["torque"]==[0]*6,"TORQUE_NOT_OFF")

class Sync:
    session_id=ID
    drag=False
    observation=Observation
    continuous=False
    direct_clock=False
    reader=schedule_candidate.DeadlineReader
    host=port.Host
    def __init__(self,root,preview=station.preview_only):
        self.lock=threading.RLock()
        self.preview=preview
        self.path=root/self.session_id
        self.token=secrets.token_hex(24)
        self.phase="locked" if self.path.exists() else "ready"
        self.reason="本次连接已使用，禁止重连" if self.phase=="locked" else ""
        self.trial=None
        self.rows=[]
        self.paired=0
        self.cancel=threading.Event()
        self.finished=threading.Event()
        self.visible=self.fresh=0
        self.failure=""
        self.end=None

    def status(self):
        with self.lock:
            t=self.trial
            start=t.start if t else None
            now=self.end or time.monotonic_ns()
            return dict(sync=True,closed=t.receipt.get("closed",False) if t else False,opened=t.receipt.get("opened",False) if t else False,phase=self.phase,ready=self.phase=="ready",reason=self.reason,
                count=self.paired if self.phase in ("saved","fault") else len(self.rows),paired=self.paired,review=self.continuous and self.phase in ("saved","fault") and (self.path/"review.html").exists(),episode=self.continuous,released=getattr(self,"released",False),drag=self.drag,folder=self.path.name if self.path.exists() else "",
                queries=len(t.req) if t else 0,seconds=max(0,(now-start)/1e9) if start else 0,
                link=t.phase if t else "等待现场启动")

    def command(self,action):
        with self.lock:
            if action=="stop" and self.phase in ("connecting","recording"):
                self.end=time.monotonic_ns()
                self.cancel.set()
                self.phase="saving"
                return
            require(action=="start" and self.phase=="ready","INVALID_BUTTON")
            require(time.monotonic()-self.visible<2,"NOT_VISIBLE")
            self.reason=""
            self.phase="connecting"
            threading.Thread(target=self.run,daemon=False).start()

    def poll(self):pass
    def on_source_error(self,reason):
        if self.phase in ("connecting","recording"):self.failure=reason

    def guard(self):
        require(not self.failure,self.failure)
        if self.cancel.is_set() and (self.trial.outstanding is None or self.trial.outstanding["tx_bytes"] is None):raise RuntimeError("USER_STOP")
        require(time.monotonic()-self.visible<2,"PAGE_LOST")
        require(time.monotonic()-self.fresh<.4,"CAMERA_STALE")

    def capture(self):
        watch=runfix.VisualGuard()
        seq=0
        try:
            while not self.finished.is_set():
                a=time.monotonic_ns()
                m,jpg=self.preview(seq,False)
                b=time.monotonic_ns()
                if jpg and m["seq"]>seq and m["age"]<250:
                    seq=m["seq"]
                    watching=not (self.drag and self.trial and self.trial.start)
                    if self.continuous:watching=watching and self.check_still
                    watch.update(jpg,watching)
                    require(not watch.reason,watch.reason)
                    self.fresh=time.monotonic()
                    t=self.trial
                    if t and t.start and not self.cancel.is_set():
                        # 源服务报告采集帧龄，主机请求区间给出采集时刻的保守上下界。
                        age=round(m["age"]*MS)
                        lo,hi=a-age-5001,b-age+5001
                        ns=(lo+hi)//2
                        if "camera_ns" in m:
                            ns=m["camera_ns"]
                            require(lo<=ns<=hi,"CAMERA_CLOCK")
                            lo=hi=ns
                        k=(ns-t.start)//PERIOD
                        if 0<=k and (self.continuous or k<LIMIT):
                            if self.continuous and len(self.frames)%10==0:require(shutil.disk_usage(self.path).free>2**30,"LOW_SPACE")
                            name=f"{seq}.jpg"
                            e.create(self.path/name,jpg)
                            self.frames.append(dict(seq=seq,slot=k,image=name,camera_ns=ns,
                                earliest_ns=lo,latest_ns=hi,source_utc_ms=m["utc_ms"],age_ms=m["age"]))
                            self.match(t,k)
                self.finished.wait(.02)
        except Exception as exc:self.failure=e.rx.problem(exc)

    def match(self,t,k):
        if not t.burst:return
        s=t.burst[-1]
        f=self.frames[-1]
        if s["slot"]==k and s["rx_ns"]<=f["earliest_ns"] and f["latest_ns"]<=s["rx_ns"]+100*MS:
            if not self.rows or self.rows[-1]!=k:self.rows.append(k)

    def reserve(self):
        station.source()
        require(shutil.disk_usage(self.path).free>2**31,"LOW_SPACE")
        self.guard()
        e.create(self.path/"reserved",self.session_id.encode())

    def run(self):
        try:
            self.path.mkdir()
            self.frames=[]
            station.source()
            port.CHECK=CHECK
            port.Reader=self.reader
            joint.COUNT=LIMIT
            require(joint.PERIOD==pair.PERIOD==PERIOD and joint.WIRE==b'{"T":105}\n',"CONFIG")
            self.trial=self.observation(self.host(),e.REAL,e.Stamp(),time.sleep,self.guard,self.reserve)
            self.execute()
        except Exception as exc:
            self.phase="fault"
            self.reason="启动或保存失败，请检查 F 盘及相机 · "+e.rx.problem(exc)

    def execute(self):
        t=self.trial
        t.receipt["id"]=self.session_id
        if self.drag and t.kind==e.REAL:
            t.kind=t.receipt["kind"]="REAL_MANUAL_DRAG_OBSERVATION"
        capture=threading.Thread(target=self.capture)
        capture.start()
        try:
            for _ in range(100):
                if self.fresh or self.failure or self.cancel.is_set():break
                time.sleep(.01)
            log=t.run()
        finally:
            self.finished.set()
            capture.join()
        self.end=self.end or t.stop or time.monotonic_ns()
        self.phase="saving"
        e.create(self.path/"rx.bin",bytes(t.raw))
        e.put(self.path/"session.json",log)
        e.put(self.path/"frames.json",self.frames)
        slots=[]
        groups={}
        for f in self.frames:groups.setdefault(f["slot"],[]).append(f)
        for r in t.req:
            k=r["slot"]
            if k is None or r["tx_ns"]>=self.end:continue
            s=r.get("decoded") if r["valid"] and r["rx_ns"]<=self.end else None
            frames=[f for f in groups.get(k,[]) if f["latest_ns"]<=self.end]
            candidates=[f for f in frames if s and s["rx_ns"]<=f["earliest_ns"]
                and f["latest_ns"]<=min(s["rx_ns"]+100*MS,t.start+(k+1)*PERIOD-1)]
            row=pair.choose(k,t.start,self.end,candidates,s)
            slots.append(dict(row,state=s,request_index=r["index"]))
        if self.continuous:
            for skip in log["skipped"]:
                k=skip["slot"]
                row=pair.choose(k,t.start,self.end,[],None)
                row.update(status="DEADLINE",state=None,request_index=None)
                slots.append(row)
            slots.sort(key=lambda row:row["slot"])
        self.paired=sum(x["paired_index"] is not None for x in slots)
        reason=log.get("reader_reason") or log["reason"] or self.failure
        if reason=="USER_STOP":reason=self.failure
        if self.continuous and log.get("serial_errors"):reason=reason or "SERIAL_ERRORS"
        if log["opened"] and not log["closed"]:reason="CLOSE_FAILED"
        e.put(self.path/"sync.json",dict(id=self.session_id,kind=t.kind,slots=slots,paired=self.paired,
            roi=list(getattr(self,"observation_roi",e.ACTIVE_XYWH)),training_eligible=False,physical_sync_ms=None,
            camera_clock="Windows monotonic camera read" if self.direct_clock else "estimated from host monotonic interval and source age",reason=reason))
        if self.continuous:self.export(slots,log,reason)
        self.reason=reason or ("采集前已取消" if not slots else f"有效配对 {self.paired}/{len(slots)}")
        self.phase="fault" if reason else "saved"

    def decorate(self,meta,visible):
        if visible and meta.get("age",0)<300:self.visible=time.monotonic()
        t=self.trial
        if not t or not t.armed:return
        meta["port"]="COM4"
        with self.lock:
            if t.start and self.phase=="connecting":self.phase="recording"
        with t.lock:s=t.observed[-1] if t.observed else None
        if s and time.monotonic_ns()-s["rx_ns"]<350*MS:
            hz=e.hz([r["rx_ns"] for r in t.burst[-10:]]) if len(t.burst)>1 else None
            f=self.frames[-1] if self.frames else None
            gap=(f["camera_ns"]-s["rx_ns"])/MS if f and f["seq"]==meta["seq"] and s["rx_ns"]<=f["earliest_ns"] and f["latest_ns"]<=s["rx_ns"]+100*MS else None
            meta["joint"]=pair.point(s,MODEL,hz,gap)

class DragSync(Sync):
    session_id="M2-005-DRAG-001"
    drag=True
    observation=DragObservation

    def reserve(self):
        previous=e.read(self.path.parent.parent/"M2-004-UI-002/session.json")
        require(previous["closed"] and previous["release_written"] and not previous["reason"]
                and previous["post"]["decoded"]["torque"]==[0]*6,"RELEASE_RECORD")
        super().reserve()

class Continuous(DragObservation):
    continuous=True
    def exchange(self,h,slot,due):
        # 保留原有每次最多 2048 字节，按已验证请求数递增总量。
        self.monitor.byte_limit=len(self.raw)+2048
        super().exchange(h,slot,due)

class EpisodeReader(schedule_candidate.DeadlineReader):
    def raw_limit(self):return self.dev.trial.monitor.byte_limit

class EpisodeHost(port.Host):
    def within_limit(self):
        t=self.trial
        return type(t) is Continuous and t.armed and t.outstanding is not None and self._calls==len(t.req)-1

class Episode(DragSync):
    session_id="M2-006"
    observation=Continuous
    reader=EpisodeReader
    host=EpisodeHost
    continuous=True
    released=False
    check_still=False

    def __init__(self,root,preview=station.preview_only):
        super().__init__(root,preview)
        prior=self.path/"session.json"
        off=root.parent/"M2-006-OFF/session.json"
        if not prior.exists() or not off.exists() or (root.parent/"M2-006-INIT").exists():return
        log=e.read(prior)
        if (log.get("reason")=="VISUAL_CHANGE" and log.get("attempts")==0 and log.get("opened") is False
                and log.get("requests")==[] and not (self.path/"reserved").exists()
                and e.sha(off)=="735770ce52f56620181ff5bc22ab3f2427c5d057d0b75f94770ae873d0dbc8e6"):
            self.path=root/"M2-006-R1"
            if self.path.exists():
                r1=self.path/"session.json"
                if not r1.exists() or e.sha(r1)!="9ebc5969a816423fad30ed547cdf52457d98b2570a637566808d619ae9423646":return
                previous=e.read(r1)
                if not previous["closed"] or previous["reason"]!="DEADLINE" or previous["serial_errors"]:return
                self.path=root/"M2-006-R2"
            if not self.path.exists():
                self.released=True
                self.phase="ready"
                self.reason="已保留①回读 · 等待②重新核对实际状态"

    def command(self,action):
        if action=="start":require(self.released,"需要本轮卸力回读")
        super().command(action)

    def reserve(self):
        previous=e.read(getattr(self,"receipt_dir",self.path.parent.parent/(self.session_id+"-OFF"))/"session.json")
        require(self.released and previous["closed"] and previous["release_written"] and not previous["reason"]
                and previous["post"]["decoded"]["torque"]==[0]*6,"RELEASE_RECORD")
        self.reserve_after_release()

    def reserve_after_release(self):
        # 枚举可能耗时较长。结束后重新建立静止基准，直到首次六轴核验结束。
        self.check_still=True
        for _ in range(12):
            self.guard()
            time.sleep(.05)
        Sync.reserve(self)

    def export(self,slots,log,reason):
        from record_m2 import evidence
        from ui_m2 import review
        import numpy as np
        path=self.path
        for row in slots:
            f=row["camera"]
            state=row["state"]
            row.update(action=None,training_eligible=False,roi_xywh=list(getattr(self,"observation_roi",e.ACTIVE_XYWH)),
                tx_ns=state["tx_ns"] if state else None,rx_ns=state["rx_ns"] if state else None,
                image=f["image"] if f else None,image_sha256=e.sha(path/f["image"]) if f else None)
        states=[s["state"] for s in slots if s["state"]]
        rx=[s["rx_ns"] for s in states]
        q=[s["q_deg"] for s in states]
        stats=dict(id=self.session_id,kind=log["kind"],training_eligible=False,action_label=None,
            start_ns=self.trial.start,stop_ns=self.end,states=len(rx),paired=self.paired,planned=len(slots),
            duration_s=(self.end-self.trial.start)/1e9 if self.trial.start else 0,
            hz=e.hz(rx) if len(rx)>1 else None,source_hz=e.hz([f["camera_ns"] for f in self.frames]) if len(self.frames)>1 else None,
            intervals_ms=evidence.distribution(np.diff(rx)/MS),span_deg=np.ptp(q,axis=0).tolist() if q else [],
            changes=sum(a!=b for a,b in zip(q,q[1:])),reason=reason or None,
            skipped=log["skipped"],missing=[s["slot"] for s in slots if s["paired_index"] is None],
            complete=bool(slots) and self.paired==len(slots) and not reason)
        if hasattr(self,"annotate"):self.annotate(slots,stats)
        evidence.csvfile(path/"joints.csv",log)
        evidence.jsonl(path/"sync.jsonl",slots)
        e.put(path/"summary.json",stats)
        if slots:e.create(path/"review.html",review(stats,slots,path))
        files=sorted(p for p in path.iterdir() if p.is_file())
        e.create(path/"SHA256SUMS","".join(f"{e.sha(p)}  {p.name}\n" for p in files).encode())
