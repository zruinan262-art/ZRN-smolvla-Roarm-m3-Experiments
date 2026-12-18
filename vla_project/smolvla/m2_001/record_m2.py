"""记录器只消费已经过独立安全校验的 5 Hz 状态及原始 MJPG，不持有串口或扭矩接口。"""
from pathlib import Path
import sys,time,threading,shutil,uuid
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"static_m1/mvp_final_001"))
from setup_mvp import e,pair,MS,require,evidence,livefix,SITE as M1
from timeline import safe_state
import cv2,numpy as np
ROOT=e.BASE/"runs/M2-001"
SOURCE=M1/"one-connection"
PERIOD=200*MS
N=25
MODEL=e.Model(e.read(SOURCE/"data/model.json"))

class Recorder:
    """ready 只能由已授权的同进程观测源提供。当前待机网页无此能力。"""
    experiment_id="M3S-SMOL-TRAIN-002.7-M2-001"

    def __init__(self,base=ROOT/"episodes",ready=None,clock=time.monotonic_ns):
        self.lock=threading.RLock()
        self.ready=ready
        self.base=base
        self.clock=clock
        self.phase="locked" if ready is None else "ready"
        self.kind="M1_ARCHIVE_CHECK" if base.parent==ROOT/"checks" else "REAL_DRAG_OBSERVATION"
        self.frames=[]
        self.raw={}
        self.requests=[]
        self.reason=None
        self.path=None
        self.start=self.end=None

    def on_source_error(self,reason):
        with self.lock:
            self.stop(reason or "SOURCE_ERROR")

    def stop(self,reason=None):
        if self.phase=="recording":
            self.end=min(self.clock(),self.start+N*PERIOD)
            self.reason=reason
            self.phase="fault" if reason else "pending"

    def poll(self):
        if self.phase=="recording":
            if not self.ready():self.stop("SOURCE_STOPPED")
            elif self.clock()>=self.start+N*PERIOD:self.stop()

    def command(self,action):
        with self.lock:
            self.poll()
            if action=="start":
                require(self.phase=="ready" and self.ready(),"NOT_AUTHORIZED")
                require(shutil.disk_usage(self.base).free>2**31,"LOW_SPACE")
                self.start=self.clock()
                self.phase="recording"
            elif action=="stop" and self.phase in ("recording","pending"):
                self.stop()
            elif action in ("save","discard") and self.phase in ("pending","fault"):
                # 放弃不进入示教库，保留决定和故障信息，不删除历史文件。
                path=self.base/uuid.uuid4().hex
                path.mkdir()
                if action=="save":self.save(path)
                e.put(path/"decision.json",dict(action=action,kind=self.kind,reason=self.reason,
                      start_ns=self.start,end_ns=self.end,training_eligible=False,frames=len(self.frames),
                      states=len(self.requests)))
                self.path=path
                self.phase="saved" if action=="save" else "discarded"
                self.raw.clear()
            else:raise RuntimeError("NOT_ALLOWED")

    def state(self,r):
        # 接入 M1 接收线程完成完整报文与设备状态检查后的请求记录。异常由源另行停机。
        with self.lock:
            if self.phase!="recording":return
            if not self.ready():
                self.stop("SOURCE_STOPPED")
                return
            try:
                require(r["valid"] is True and r.get("decoded") and not r.get("excluded"),"BAD_RESPONSE")
                if r["tx_ns"]<self.start:return
                k=(r["tx_ns"]-self.start)//PERIOD
                if k>=N:return
                p=r["decoded"]
                safe_state(p)
                require(r["tx_ns"]<=r["rx_ns"]==p["rx_ns"] and p["index"]==r["index"] and
                        (not self.requests or (self.requests[-1]["slot"]<k and
                         self.requests[-1]["rx_ns"]<r["tx_ns"] and self.requests[-1]["index"]<r["index"])),"ORDER")
                self.requests.append(dict(r,slot=k,decoded=dict(p,slot=k)))
            except Exception:
                self.stop("INVALID_FEEDBACK")
                raise

    def frame(self,f,jpeg):
        with self.lock:
            if self.phase!="recording":return
            if not self.ready():
                self.stop("SOURCE_STOPPED")
                return
            if f["camera_ns"]>=self.start+N*PERIOD:
                self.poll()
                return
            if f["camera_ns"]<self.start:return
            if not (len(self.frames)<400 and len(jpeg)==f["n"] and jpeg.startswith(b"\xff\xd8") and
                    (not self.frames or (self.frames[-1]["camera_ns"]<f["camera_ns"] and self.frames[-1]["seq"]<f["seq"]))):
                self.stop("FRAME_ERROR")
                raise ValueError("FRAME_ERROR")
            self.frames.append(dict(f))
            self.raw[f["seq"]]=bytes(jpeg)

    def paired(self):
        # 始终使用和保存时相同的时间格与配对阈值，避免预览误报有效组数。
        if self.start is None:return []
        end=self.end or self.start+N*PERIOD
        return [s for r in self.requests if (s:=pair.choose(
            r["slot"],self.start,end,self.frames,r["decoded"]))["paired_index"] is not None]

    def status(self):
        with self.lock:
            self.poll()
            elapsed=0 if self.start is None else ((self.end or self.clock())-self.start)/1e9
            return dict(phase=self.phase,paired=len(self.paired()),seconds=round(elapsed,2),count=len(self.requests),
                        ready=self.phase=="ready" and bool(self.ready()),reason=self.reason,
                        hz=e.hz([r["rx_ns"] for r in self.requests]),review=self.phase=="saved" and bool(self.frames))

    def save(self,path):
        log=dict(kind=self.kind,start_ns=self.start,stop_ns=self.end,requests=self.requests,clock="WINDOWS_MONOTONIC_NS")
        rows=pair.slots(log,self.frames)
        (path/"source").mkdir()
        for f in self.frames:
            data=self.raw[f["seq"]]
            img=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
            require(img is not None and img.shape==(1080,1920,3),"BAD_JPEG")
            e.create(path/"source"/f'{f["seq"]:06}.jpg',data)
        for s in rows:
            s.update(id=self.experiment_id,roi=None,roi_xywh=list(e.ACTIVE_XYWH))
            if s["camera"]:
                s["image"]=f'source/{s["camera"]["seq"]:06}.jpg'
                s["image_sha256"]=e.sha(path/s["image"])
        gaps=[s["host_gap_ms"] for s in rows if s["state"]]
        rx=[r["rx_ns"] for r in self.requests]
        flags=dict(kind=self.kind,training_eligible=False,action_label="ACTION_LABEL_UNAVAILABLE",
                   replay_allowed=False,action_adapter="LOCKED")
        stats=dict(**flags,id=self.experiment_id,start_ns=self.start,stop_ns=self.end,duration_s=(self.end-self.start)/1e9,
            hz=e.hz(rx),source_hz=e.hz([f["camera_ns"] for f in self.frames]),states=len(rx),
            raw_frames=len(self.frames),paired=len(gaps),planned=N,pct=100*len(gaps)/N,
            gaps_ms=evidence.distribution(gaps),intervals_ms=evidence.distribution(np.diff(rx)/MS),
            missing=[s["slot"] for s in rows if not s["state"]],reason=self.reason,
            complete=self.reason is None and self.end-self.start==N*PERIOD and len(rx)==N and len(gaps)==N)
        evidence.csvfile(path/"joints.csv",log)
        evidence.jsonl(path/"sync.jsonl",rows)
        e.put(path/"camera.json",self.frames)
        e.put(path/"summary.json",stats)
        if self.frames:
            from ui_m2 import review
            e.create(path/"review.html",review(stats,rows,path))
        files=sorted(p for p in path.rglob("*") if p.is_file())
        e.create(path/"SHA256SUMS","".join(f"{e.sha(p)}  {p.relative_to(path).as_posix()}\n" for p in files).encode())
