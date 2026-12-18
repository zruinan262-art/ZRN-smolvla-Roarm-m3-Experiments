"""未来实机 RX05 的单次入口。本次准备不生成现场授权文件，不触碰 Windows 设备。
没有定时启动或重试。上电由用户独立现场操作，必须已稳定且已另行授权才允许接收。
"""
from pathlib import Path
import os
import json
import sys
import threading
import time
import shutil
# Windows 使用 -I 启动时不会添加脚本目录。仅加入本次固定的 RX05 源码目录。
sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline import (SITE,ID,REAL,CLOCK,HERE,BASE,RX04,CHECK,Frames,
                      Model,sha,read,put,need,create,check_config)
from receive import Link, Stamp, run_passive, last
from dashboard import live
from archive import deliver, jpeg

PERMIT=SITE/"onsite-authorized.json"
SESSION=SITE/"one-passive-observation"
OLD=BASE/"static/resume-20261217T134916Z/preview-dk_gi_n0"
CORE=BASE.parents[1]/"Camera/CAM-001/Software/tools/capture_core.py"
PINNED=("timeline.py","archive.py","receive.py","powered.py","dashboard.py","scrubber.js","scrubber.html",
        "../windows_rx.py","../windows_static.py","../phase1.json","../rx04_once.py","../rx03_once.py",
        "../overrun_evidence.py","../camera_enum.ps1","../resume_001/observations.py",
        "../resume_001/camera_run.py","../resume_001/preview.py","../resume_001/inventory.py",
        "../resume_001/desk.py","../resume_001/live.js","../resume_001/live.html",
        "../../teach_mock/desk.js","../../teach_mock/desk.html","../../../m3s/camera/fast_track_002/jpeg_transport.py")


def current_sources():
    return {s:sha(HERE/s) for s in PINNED}


def scope(auth):
    # 持久化软件规则、此前 RX04 授权、仅确认上电均不能放行开口。
    required=dict(id=ID,port="COM4",scope="ONE_POWERED_PASSIVE_OBSERVATION",opens=1,
                  tx=0,seconds=10,hz=10,query=False,motion=False,torque_change=False,
                  reset=False,replay=False,reconnect=False,training=False,
                  workspace_clear=True,physical_stop_ready=True,fall_protection=True,
                  power_on_confirmed_by_user=True,stable_no_alarm=True,
                  reset_risk_acknowledged=True,serial_separately_authorized=True,
                  other_clients_closed=True)
    need(type(auth) is dict and all(type(auth.get(k)) is type(v) and auth[k]==v
                                   for k,v in required.items()),"MISSING_SEPARATE_ONSITE_AUTHORIZATION")


def preflight():
    need(PERMIT.is_file(),"NO_ONSITE_AUTHORIZATION")
    need(os.name=="nt" and SITE.drive=="F:" and sys.flags.isolated and sys.dont_write_bytecode
         and len(sys.argv)==1 and not SESSION.exists(),"ONCE_WINDOWS_F_ONLY")
    auth=read(PERMIT)
    scope(auth)
    check_config()
    plan=read(CHECK/"prepared.json")
    need(auth["prepared_sha256"]==sha(CHECK/"prepared.json") and plan["files"]==current_sources()
         and plan["camera_core_sha256"]==sha(CORE) and plan["id"]==ID
         and plan["geometry_sha256"]==sha(CHECK/"model.json")
         and plan["rx04_sha256"]==sha(RX04/"observations/open.json")
         and read(RX04/"observations/open.json")["closed"]
         and shutil.disk_usage(SITE).free>2**31,"DRIFT_OR_SPACE")
    return sha(PERMIT)


def release_old_camera():
    # 获准联合实测后才交接相机。仅针对原预览会话，不关闭其他窗口或未知进程。
    status=read(OLD/"current.json")
    if status["stage"]=="STOPPED":
        return
    need(status["pid"]==13044 and status["stage"]=="PREVIEW" and status["saved"]==0
         and status["roi"]==[560,4,1328,1055] and status["serial_opens"]==0,"CAMERA_OWNER")
    create(OLD/"stop",ID.encode())
    deadline=time.monotonic()+8
    while time.monotonic()<deadline:
        if read(OLD/"current.json")["stage"]=="STOPPED":
            return
        time.sleep(.1)
    raise RuntimeError("OLD_PREVIEW_NOT_RELEASED")


def main():
    permit_sha=preflight()
    os.environ["TEMP"]=os.environ["TMP"]=str(SITE/"tmp")
    import camera_run as camera
    from preview import Panel
    from capture_core import read_frame
    from collections import deque
    test=b"RX05 memory check"
    need(last.dpapi(last.dpapi(test),True)==test,"DPAPI")
    geometry=read(CHECK/"model.json")
    link=Link(REAL,Stamp(),Model(geometry))

    class View(Panel):
        def read(self,shown,visible):
            info,frame=super().read(shown,visible)
            info.update(rx05=link.status(),count=link.saved)
            return info,frame

    SESSION.mkdir(exist_ok=False)
    run=SESSION/"data"
    run.mkdir()
    (run/"frames").mkdir()
    put(SESSION/"begin.json",dict(id=ID,permit_sha256=permit_sha,utc=last.rx.utc()))
    ui=View(SESSION,camera.roi(),"COM4",observation=link.point)
    ui.html=live()
    ui.start()
    recent=deque(maxlen=61)
    device=last.Native()  # 仅绑定系统 API。唯一的开口动作由 Receiver 在通过所有检查后发起。
    result={}
    worker=None
    grid=None
    seq=0
    heartbeat_at=0
    archived=False

    def ready():
        need(not ui.stop.is_set() and not link.cancel.is_set() and not ui.error,"CAMERA_UNAVAILABLE")
        need(recent and 0<=time.monotonic_ns()-recent[-1]<600_000_000,"CAMERA_STALLED")
        need(ui.acks>=5 and time.monotonic()-ui.received<2 and ui.free>2**31,"VIEW_OR_STORAGE")
        if not link.attempts:
            need(sha(PERMIT)==permit_sha and not (SESSION/"cancel").exists(),"WITHDRAWN")
            check_config()

    def observe():
        try:
            result["output"]=run_passive(device,run,link,ready)
        except BaseException as ex:
            link.halt(last.rx.problem(ex))
            result["failure"]=last.rx.problem(ex)
        finally:
            link.done.set()

    def save(k,row,image):
        jpeg.publish(run/"frames"/f"{k:04}.jpgbox",image,**row,slot=k,session=run.name)
        link.saved+=1

    def finish():
        if "output" not in result:
            put(SESSION/"aborted.json",dict(reason=result.get("failure","PRECHECK"),state=link.status()))
            return
        record,normal,fragment=result["output"]
        put(SESSION/"handle.json",record)
        need(not record["opened"] or record["closed"],"NO_CLOSURE_RECEIPT")
        record["sealed"]={}
        for name,data in (("passive",normal),("quarantine",fragment)):
            if data:
                record["sealed"][name]=last.save_payload(run,name,data)
        if grid is not None and link.start is not None:
            deliver(run,record,grid,link.states,geometry)
        else:
            put(run/"receiver.json",record)
        put(SESSION/"finished.json",dict(id=ID,utc=last.rx.utc(),state=link.status(),
              faults=record["faults"],closed=record["closed"],full_window=record["full_window"],
              next_phase=False,receiver_sha256=sha(run/"receiver.json")))
        print("RX05",link.status(),"TX=0",flush=True)

    def heart():
        nonlocal heartbeat_at
        heartbeat_at=time.monotonic()
        ui.free=shutil.disk_usage(SITE).free
        d=dict(id=ID,utc=last.rx.utc(),**ui.summary(),rx05=link.status(),read_seq=seq)
        tmp=SESSION/"current.partial"
        tmp.write_text(json.dumps(d,ensure_ascii=False),encoding="utf8")
        try:
            tmp.replace(SESSION/"current.json")
        except PermissionError:
            pass

    try:
        release_old_camera()
        with camera.opened(SESSION,1) as cap:
            ui.set_stage("WARM")
            start=time.monotonic()
            while not ui.stop.is_set():
                before=time.monotonic_ns()
                img,ts=read_frame(cap)
                stamp=time.time_ns()
                need(img.shape==(1080,1920,3),"IMAGE_SIZE")
                seq+=1
                recent.append(ts)
                rate=None if len(recent)<2 else (len(recent)-1)*1e9/(ts-recent[0])
                if seq==12:
                    os.startfile("http://"+ui.address+"/")
                if worker is None:
                    need(time.monotonic()-start<50,"PREVIEW_TIMEOUT")
                    if ui.acks>=5 and ui.visible>=3:
                        ready()
                        ui.set_stage("TEST")
                        worker=threading.Thread(target=observe,name="RX05_PASSIVE",daemon=False)
                        worker.start()
                if link.start is not None and grid is None:
                    grid=Frames(REAL,CLOCK,link.start,save)
                if grid is not None and (link.stop is None or ts<link.stop):
                    grid.add(img,(seq,before,ts,stamp))
                ui.count=link.saved
                ui.push(img,seq,ts,stamp,rate)
                if time.monotonic()-heartbeat_at>.5:
                    if (SESSION/"cancel").exists():
                        link.cancel.set()
                    heart()
                if worker is not None and not worker.is_alive() and not archived:
                    archived=True
                    finish()
                    heart()
                if archived and time.monotonic()-ui.received>125:
                    break
    finally:
        link.cancel.set()
        if worker is not None:
            worker.join()
        ui.close()
        heart()
        if worker is not None and not archived:
            if grid is None and link.start is not None:
                grid=Frames(REAL,CLOCK,link.start,save)
            finish()


if __name__=="__main__":
    main()
