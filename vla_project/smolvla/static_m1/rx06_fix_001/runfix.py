"""RX06-FIX-001、RX07、RX08 同一进程同一窗口。独立线程执行唯一一次串口会话。"""
import sys,os,time,threading,json,shutil
from pathlib import Path
from collections import deque
sys.path.insert(0,str(Path(__file__).resolve().parent))
from experiment import (ID,REAL,SITE,SESSION,OLD,DATA,RX05,Stamp,MS,PERIOD,COUNT,
                   rx,read,create,sha,put,hz,require,Model,ACTIVE_XYWH,ROI_SHA)
from authfix import preflight,verify,PERMIT
from native import Camera
from port import Host
from reader import StreamTrial
from livefix import live
from pair import Buffer,point
from evidence import save_native,slots
from inventory import CAM_SHA,roi,camera
from rx04_once import dpapi
import cv2
import numpy as np

from capture08 import VisualGuard,View
from inspect_fragment import inspect

def handover():
    require(read(OLD/"current.json")["stage"]=="STOPPED" and read(OLD/"finished.json")["closed"],"OLD_OWNER")

def main():
    permit=preflight()
    cv2.setNumThreads(1)
    geometry=read(RX05/"checks/model.json")
    model=Model(geometry)
    html=live()
    require(dpapi(dpapi(b"rx08"),True)==b"rx08","PROTECTED_STORAGE")
    SESSION.mkdir(exist_ok=False)
    DATA.mkdir()
    put(SESSION/"begin.json",dict(id=ID,kind=REAL,utc=rx.utc(),permit_sha256=permit))
    ui=View(SESSION,roi(),None)
    ui.html=html
    guard=VisualGuard()
    device=Host()
    cam=Camera()
    stamps=dict(first=cam.offset)
    history=deque(maxlen=61)
    finished=threading.Event()
    thread=None
    writer=None
    metrics={}
    bad=deque(maxlen=100)
    failed_frames=0
    consecutive=0
    count=0
    last_heart=0
    recent=[]
    failure=None
    last_publish=0

    def check():
        require(not ui.stop.is_set() and not ui.error,"PREVIEW_STOP")
        require(not guard.reason,guard.reason or "VISUAL_CHANGE")
        require(guard.last is not None and time.monotonic_ns()-guard.last<300*MS,"CAMERA_STALLED")
        require(ui.acks>=4 and ui.free>2**31 and time.monotonic()-ui.received<2,"VIEW_OR_SPACE")

    def reserve():
        require(verify()==permit and not (SITE/"cancel").exists(),"AUTH_WITHDRAWN")
        check()
        stamps["before_open"]=cam.align()
        require(abs(stamps["before_open"]["offset_ns"]-cam.offset["offset_ns"])<MS,"CLOCK_DRIFT")
        put(DATA/"attempt.json",dict(id=ID,utc=rx.utc(),max_opens=1,max_queries=101,reconnect=False,
                                      kind=REAL,permit_sha256=permit))
        ui.port="COM4"

    trial=StreamTrial(device,REAL,Stamp(),time.sleep,check,reserve)
    buffer=Buffer(trial)
    def status():
        with trial.lock:
            rate=hz([x["rx_ns"] for x in trial.burst])
            return dict(phase=trial.phase,reason=trial.reason,calls=len(trial.req),
              valid=len(trial.observed),hz=rate,matched=buffer.matched,gap=buffer.last_gap,
              opens=trial.receipt["attempts"],closes=trial.receipt["closes"],
              rx06_pass=trial.receipt["rx06_pass"])
    ui.status=status
    def execute():
        try:
            log=trial.run()
            # 此时唯一句柄已在 finally 中释放。先持久化关闭凭据，再做文件导出。
            put(SESSION/"handle.json",log)
            print("SERIAL END",rx.utc(),status(),flush=True)
        finally:
            finished.set()

    def archive():
        try:
            stamps["after_close"]=cam.align()
            alarm=dict(camera_change_fraction=guard.max_ratio,threshold=.005,samples=guard.samples,reason=guard.reason)
            n=save_native(DATA,trial,buffer,geometry,stamps,alarm)
            log=trial.receipt
            if "probe" in metrics:
                sample,raw=metrics["probe"]
                create(DATA/"rx06-probe.jpg",raw)
                put(DATA/"rx06-probe.json",dict(**sample,kind=REAL,paired=False,action=None,training_eligible=False))
            if log["reason"] and trial.raw and log["requests"] and not log["requests"][-1]["valid"]:
                req=log["requests"][-1]
                fragment=inspect(bytes(trial.raw[req["rx_offset"]:]))
                fragment.update(index=req["index"],label="DIAGNOSTIC_ONLY",reason=log["reason"])
                put(DATA/"partial.json",fragment)
            put(DATA/"preview-check.json",dict(invalid=failed_frames,samples=list(bad)))
            put(SESSION/"finished.json",dict(id=ID,kind=REAL,utc=rx.utc(),state=status(),closed=log["closed"],
               frames=n,receiver_sha256=sha(DATA/"receiver.json"),next_phase=False))
            print("DATA END",n,flush=True)
        except BaseException as ex:
            put(SESSION/"archive-error.json",dict(reason=rx.problem(ex)))
            raise

    def heart():
        nonlocal last_heart
        last_heart=time.monotonic()
        ui.free=shutil.disk_usage(SITE).free
        d=dict(id=ID,kind=REAL,utc=rx.utc(),**ui.summary(),rx08=status(),read_count=count,invalid_frames=failed_frames)
        if not finished.is_set() and len(recent)<450:
            recent.append(d)
        temp=SESSION/"current.pending"
        temp.write_text(json.dumps(d,allow_nan=False),encoding="utf8")
        try:temp.replace(SESSION/"current.json")
        except PermissionError:pass
        if (SITE/"cancel").exists():trial.abort.set()

    ui.start()
    try:
        index,digest=camera.directshow()
        require(digest==CAM_SHA,"CAMERA_IDENTITY")
        handover()
        print("PREVIEW HANDOVER",rx.utc(),ui.address,flush=True)
        with cam:
            ui.set_stage("WARM")
            put(SESSION/"camera.json",dict(id=ID,utc=rx.utc(),device="CAM-001",vid_pid="05A3:9230",
                backend="DirectShow MJPG sample callback",index=index,sha256=digest,width=1920,
                height=1080,fourcc="MJPG",roi_xywh=list(ACTIVE_XYWH),roi_sha256=ROI_SHA,original_jpeg=True))
            start=time.monotonic()
            while not ui.stop.is_set():
                sample=cam.read()
                if sample is None:
                    time.sleep(.001)
                    if not count:
                        require(time.monotonic()-start<15,"FIRST_FRAME_TIMEOUT")
                    elif time.monotonic_ns()-history[-1]>2_000*MS:
                        raise RuntimeError("CAMERA_DISCONNECTED")
                    continue
                jpg,meta=sample
                t=meta["camera_ns"]
                active=trial.receipt["attempts"] and not finished.is_set()
                try:
                    light=guard.update(jpg,active)
                except (cv2.error,RuntimeError) as err:
                    if not isinstance(err,cv2.error) and str(err)!="PREVIEW_DECODE":raise
                    bad.append(meta)
                    failed_frames+=1
                    consecutive=0
                    if active:guard.reason="PREVIEW_DECODE"
                    require(time.monotonic()-start<15 if not history else t-history[-1]<2000*MS,"BAD_MJPEG_STREAM")
                    continue
                count+=1
                consecutive+=1
                history.append(t)
                rate=hz(history)
                if active and trial.phase=="RX06" and "probe" not in metrics:
                    metrics["probe"]=(meta,jpg)
                if count==1:
                    image=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_COLOR)
                    require(image is not None and image.shape==(1080,1920,3),"RAW_FORMAT")
                if count==12:
                    os.startfile("http://"+ui.address+"/")
                if thread is None:
                    require(time.monotonic()-start<55,"PREVIEW_TIMEOUT")
                    if consecutive>=40 and ui.acks>=5 and ui.visible>=3 and time.monotonic()-ui.received<1:
                        check()
                        ui.set_stage("TEST")
                        thread=threading.Thread(target=execute,name="RX06-FIX-001",daemon=False)
                        thread.start()
                target=None
                if writer is None and trial.start is not None:
                    target=buffer.step(meta,jpg)
                    ui.count=buffer.selected
                if target:
                    chosen,raw,record,lag=target
                    joint=point(record,model,status()["hz"],lag) if record else None
                    ui.publish(chosen,raw,light,rate,joint)
                    last_publish=t
                elif (trial.start is None or finished.is_set()) and t-last_publish>75*MS:
                    joint=None
                    if trial.phase=="RX06" and trial.observed:
                        s=trial.observed[0]
                        if 0<=t-s["rx_ns"]<=150*MS:
                            joint=point(s,model,None,None)
                    ui.publish(meta,jpg,light,rate,joint)
                    last_publish=t
                if finished.is_set() and writer is None:
                    if trial.start is not None:
                        final=slots(trial.receipt,[a for a in buffer.frames if a["camera_ns"]<trial.stop])
                        buffer.matched=sum(s["paired_index"] is not None for s in final)
                        ui.count=sum(s["camera"] is not None for s in final)
                    writer=threading.Thread(target=archive,name="RX08-save",daemon=False)
                    writer.start()
                    put(SESSION/"display.json",recent)
                    heart()
                if time.monotonic()-last_heart>(.14 if writer is None else .6):heart()
                if writer is not None and time.monotonic()-ui.received>600:break
    except BaseException as ex:
        trial.abort.set()
        failure=rx.problem(ex)
        raise
    finally:
        trial.abort.set()
        if thread is not None:thread.join()
        if writer is not None:writer.join()
        if thread is not None and writer is None:
            archive()
        if failure is not None:
            put(SESSION/"camera-error.json",dict(reason=failure,utc=rx.utc(),state=status()))
        ui.close()
        heart()

if __name__=="__main__":
    main()
