"""CAM-001-USB-RECOVER-001 · 同进程相机及示教台。启动不执行串口任务。"""
import sys,os,time,threading,subprocess,shutil,json
from pathlib import Path
from collections import deque
sys.path.insert(0,str(Path(__file__).resolve().parent))
import whole as w
from setup_mvp import e,require,runfix
from inventory import roi
import native,cv2,numpy as np
from preview import ThreadingHTTPServer,Handler
ROOT=w.ROOT.parent/"CAM-001-USB-RECOVER-001"
HASH="25b7291099cf3a0933fe53daa846b6f8fedcd23f5ff9552890a33c88971d8622"

def serve(ball=False):
    require(e.sha(ROOT/"rx08-camera.dll")==HASH,"CAMERA_DLL")
    require(list(roi())==list(e.ACTIVE_XYWH),"ROI")
    native.CHECK=ROOT
    cam=native.Camera()
    view=runfix.View(ROOT,list(roi()),None)
    view.srv.server_close()
    view.srv=ThreadingHTTPServer(("127.0.0.1",55909),Handler)
    view.srv.panel=view
    view.address="127.0.0.1:55909"
    view.thread=threading.Thread(target=view.srv.serve_forever,daemon=True)
    view.status=lambda:dict(phase="CLOSED",source="CAMERA_ONLY")
    def source():
        with view.lock:
            require(not view.stop.is_set() and view.shot and view.roi==list(e.ACTIVE_XYWH)
                    and 0<=time.monotonic_ns()-view.shot[2]<400_000_000,"CAMERA_STALE")
    w.station.source=source
    def direct(seq,visible):
        # 复用同一进程已发布的 MJPG 与原生读帧时间，不经 HTTP 往返估计帧龄。
        with view.lock:
            require(view.roi==list(e.ACTIVE_XYWH) and view.stage=="PREVIEW" and view.shot,"CAMERA_SOURCE")
            info,jpg,ts=view.shot
            return dict(info,camera_ns=ts,age=(time.monotonic_ns()-ts)/1e6),jpg if seq!=info["seq"] else b""
    if ball=="multi":
        root=w.ROOT.parent/"M2-011/HUMAN_ASSISTED"
        root.mkdir(parents=True,exist_ok=True)
        rec=w.MultiEpisode(root,direct)
        digest=os.environ.get("M2_WEB_CHECK_SHA256")
        if digest and os.environ.get("M2_AFTER_POWER_OFF")!="1":
            rec.bind_web_check(digest)
        resume=os.environ.get("M2_RESUME_PREVIEW")
        if resume and not digest and os.environ.get("M2_AFTER_POWER_OFF")!="1":
            rec.resume_preview(resume)
        review=os.environ.get("M2_PAGE_REVIEW")
        if review:rec.restore_page_review(review)
        selection=os.environ.get("M2_PRESELECT")
        if selection:
            layout,code=selection.split("-")
            rec.mark(dict(take=rec.path.name,layout=layout,code=code))
    elif ball in ("assisted","resume-assisted","assisted-r1","assisted-r2","saved-r2"):
        root=w.ROOT.parent/"M2-010.1/HUMAN_ASSISTED"
        root.mkdir(parents=True,exist_ok=True)
        rec=w.AssistedEpisode(root,direct)
        if ball=="saved-r2":rec.restore_saved()
        if ball=="resume-assisted":rec.resume_unused_recording()
        if ball in ("assisted-r1","assisted-r2"):rec.prepare_r1(after_visual=ball=="assisted-r2")
    else:rec=(w.BallEpisode if ball else w.Episode)(w.ROOT,direct)
    rec.direct_clock=True
    def local_preview(shown,visible):
        # Use the same guarded camera producer without a second localhost HTTP request.
        source()
        meta,jpg=view.read(shown,visible)
        require(meta.pop("rx08")["phase"]=="CLOSED" and meta["stage"]=="PREVIEW"
                and meta["roi"]==list(e.ACTIVE_XYWH),"PREVIEW_ONLY")
        return meta,jpg
    panel=w.WholePanel(rec,local_preview if ball=="multi" else w.station.preview_only,55914 if ball=="multi" else 55913 if ball in ("assisted-r2","saved-r2") else 55912 if ball=="assisted-r1" else 55911 if ball=="resume-assisted" else 55910 if ball=="assisted" else 55907)
    url='http://'+panel.address+'/'
    clock=deque(maxlen=60)
    guard=runfix.VisualGuard()
    last=report=0
    ui=None
    t0=time.monotonic()
    view.start()
    try:
        with cam:
            view.set_stage("PREVIEW")
            while not view.stop.is_set():
                if ui and not ui.is_alive():break
                sample=cam.read()
                if sample is None:
                    require(time.monotonic()-t0<5,"NO_NEW_FRAME")
                    time.sleep(.002)
                    continue
                t0=time.monotonic()
                jpg,m=sample
                ts=m["camera_ns"]
                clock.append(ts)
                if len(clock)<3 or ts-last<(50_000_000 if rec.phase=="recording" else 75_000_000):continue
                last=ts
                if ui is None:
                    image=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_COLOR)
                    require(image.shape==(1080,1920,3),"FORMAT")
                    view.publish(m,jpg,guard.update(jpg,False),e.hz(clock),None)
                    ui=threading.Thread(target=panel.srv.serve_forever,args=(.05,),daemon=True)
                    ui.start()
                    if ball!="multi" or os.environ.get("M2_REUSE_TAB")!="1":
                        os.startfile(url)
                else:
                    try:light=guard.update(jpg,False)
                    except RuntimeError as exc:
                        if str(exc)!="PREVIEW_DECODE":raise
                        panel.rec.on_source_error("PREVIEW_DECODE")
                        if panel.onsite.active:panel.onsite.cancelled=True
                        print("PREVIEW_DECODE",e.rx.utc(),flush=True)
                        continue
                    view.publish(m,jpg,light,e.hz(clock),None)
                if t0-report>1:
                    view.free=shutil.disk_usage(ROOT).free
                    temp=ROOT/'current.pending'
                    temp.write_text(json.dumps(dict(utc=e.rx.utc(),**view.summary(),panel=url,format="1920x1080 MJPG",camera=e.read(ROOT/"changed.json")["camera"])))
                    # Windows readers may briefly prevent atomic replacement.
                    try:
                        temp.replace(ROOT/'current.json')
                    except PermissionError:
                        print("Heartbeat busy; retry next update",flush=True)
                    report=t0
    finally:
        view.close()
        if ui:panel.srv.shutdown()
        panel.srv.server_close()
        print("CAMERA RELEASED",e.rx.utc(),flush=True)

if __name__=="__main__":
    require(os.name=="nt" and sys.flags.isolated and sys.dont_write_bytecode,"WINDOWS_ONLY")
    if sys.argv[1:]==["serve"]:serve()
    elif sys.argv[1:]==["red-ball"]:serve(ball=True)
    elif sys.argv[1:]==["assisted"]:serve(ball="assisted")
    elif sys.argv[1:]==["resume-assisted"]:serve(ball="resume-assisted")
    elif sys.argv[1:] in (["assisted-r1"],["assisted-r2"],["saved-r2"],["multi"]):serve(ball=sys.argv[1])
    elif len(sys.argv)==1 or sys.argv[1:] in (["open-assisted"],["open-resume-assisted"],["open-assisted-r1"],["open-assisted-r2"],["open-saved-r2"],["open-multi"]):
        with (ROOT/"preview.log").open("ab") as log:
            p=subprocess.Popen([sys.executable,"-I","-B","-X","utf8",__file__,sys.argv[1].removeprefix("open-") if sys.argv[1:] else "serve"],cwd=ROOT,
              stdin=subprocess.DEVNULL,stdout=log,stderr=log,close_fds=True,
              creationflags=subprocess.DETACHED_PROCESS|subprocess.CREATE_NEW_PROCESS_GROUP)
        print("CAM-001 preview",p.pid)
