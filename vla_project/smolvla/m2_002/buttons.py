"""串口未接入时，独立记录现有预览的原始 MJPG。来源明确标为仅相机。"""
import time,threading,shutil,json,uuid
from record_m2 import MS,e,require

class CameraLog:
    def __init__(self,base,feed):
        self.base,self.feed=base,feed
        self.lock=threading.RLock()
        self.phase="ready"
        self.reason=""
        self.count=self.duration=0
        self.path=None
        self.last_client=time.monotonic()

    def status(self):
        with self.lock:
            active=self.phase=="recording"
            return dict(phase=self.phase,ready=not active,count=self.count,review=False,reason=self.reason,
                        seconds=round((time.monotonic_ns()-self.start_ns)/1e9 if active else self.duration,2),
                        folder=self.path.name if self.path else "",camera_only=True)

    def command(self,action):
        with self.lock:
            if action=="stop" and self.phase=="recording":
                self.finish("")
                return
            require(action=="start" and self.phase!="recording","INVALID_BUTTON")
            try:
                self.base.mkdir(exist_ok=True)
                require(shutil.disk_usage(self.base).free>2**30,"LOW_DISK")
                path=self.base/(time.strftime("%Y%m%d-%H%M%S-")+uuid.uuid4().hex[:6])
                path.mkdir()
                self.index=(path/"frames.jsonl").open("x",encoding="utf8")
            except (OSError,RuntimeError):
                self.phase,self.reason="fault","F 盘不可写或剩余空间不足 1 GiB"
                return
            self.path=path
            self.start_ns=time.monotonic_ns()
            self.count=self.duration=0
            self.reason=""
            self.phase="recording"
            self.done=threading.Event()
            self.last_client=time.monotonic()
            threading.Thread(target=self.capture,args=(self.done,),daemon=True).start()

    def finish(self,reason):
        self.done.set()
        self.duration=(time.monotonic_ns()-self.start_ns)/1e9
        self.reason=reason or ("" if self.count else "没有收到新画面")
        try:
            self.index.close()
            e.put(self.path/"summary.json",dict(kind="CAMERA_ONLY",start_ns=self.start_ns,
                duration_s=self.duration,frames=self.count,roi=list(e.ACTIVE_XYWH),
                joint_samples=0,training_eligible=False,reason=self.reason))
        except OSError:self.reason="F 盘保存不完整，请检查目录"
        self.phase="fault" if self.reason else "saved"

    def poll(self):
        with self.lock:
            if self.phase=="recording" and time.monotonic()-self.last_client>15:
                self.finish("页面失联，已停止采集")

    def on_source_error(self,reason):
        with self.lock:
            if self.phase=="recording":self.finish("预览中断，已停止采集")

    def capture(self,done):
        # 直接读取原服务，切到后台时不依赖浏览器的刷新频率。
        seq=0
        due=last=time.monotonic_ns()
        try:
            while not done.wait(max(0,(due-time.monotonic_ns())/1e9)):
                meta,jpg=self.feed(seq,False)
                now=time.monotonic_ns()
                due+=200*MS
                if due<=now:due=now+200*MS
                with self.lock:
                    if done.is_set():return
                    if now-last>1000*MS:
                        self.finish("相机无新帧，采集已停止")
                        return
                    if not jpg or meta["seq"]<=seq or meta["age"]>300:continue
                    if shutil.disk_usage(self.base).free<2**30:
                        self.finish("F 盘空间不足，采集已停止")
                        return
                    seq=meta["seq"]
                    name=f"{self.count:06d}.jpg"
                    e.create(self.path/name,jpg)
                    self.index.write(json.dumps(dict(image=name,source_seq=seq,source_utc_ms=meta["utc_ms"],
                        received_ns=now,age_ms=meta["age"]))+"\n")
                    self.index.flush()
                    self.count+=1
                    last=now
        except Exception:
            with self.lock:
                if not done.is_set():self.finish("画面读取或写盘失败，已停止采集")
