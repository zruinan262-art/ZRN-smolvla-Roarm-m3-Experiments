"""授权只适用于本轮日期、固定代码和不可重复的独立实验目录。"""
import os
import sys
import shutil
from joint import (HERE,ID,CHECK,SITE,DATA,SESSION,OLD,RX05,sha,read,put,
                   require,check_config,WIRE,REAL)

PERMIT=SITE/"onsite.json"
PLAN=CHECK/"prepared.json"
ASSETS=("joint.py","native.py","pair.py","desk08.py","evidence.py","capture08.py",
        "permit.py","launch_once.py","source.c","build_camera.py",
        "../rx05/timeline.py","../rx05/receive.py","../rx05/scrubber.html","../rx05/scrubber.js",
        "../windows_rx.py","../rx04_once.py","../rx03_once.py","../windows_static.py",
        "../overrun_evidence.py","../camera_enum.ps1","../phase1.json",
        "../resume_001/inventory.py","../resume_001/observations.py","../resume_001/preview.py",
        "../resume_001/desk.py","../resume_001/live.html","../resume_001/live.js",
        "../../teach_mock/desk.js","../../teach_mock/desk.html")
def fingerprints():
    return dict(id=ID,files={p:sha(HERE/p) for p in ASSETS},
            dll_sha256=sha(CHECK/"rx08-camera.dll"),model_sha256=sha(RX05/"checks/model.json"),
            rx05_close_sha256=sha(OLD/"finished.json"))

def scope():
    return dict(id=ID,kind=REAL,port="COM4",camera="CAM-001",baud=115200,scope="ONE_CONNECTION",
        max_open=1,max_probe=1,max_burst=100,max_writes=101,hz=10,duration_s=10,
        only_json=WIRE[:-1].decode("ascii"),framing="LF",user_confirmed_site=True,
        safety_watch=True,physical_stop_ready=True,stable_power=True,no_other_clients=True,
        motion=False,torque_change=False,reconnect=False,configuration=False,training=False)

def verify():
    require(sha(PLAN)==read(PERMIT)["plan_sha256"],"WRONG_PLAN")
    auth=read(PERMIT)
    require(all(type(auth.get(k)) is type(v) and auth[k]==v for k,v in scope().items()),"AUTHORIZATION")
    check_config()
    require(read(PLAN)==fingerprints(),"CHANGED")
    last=read(OLD/"finished.json")
    require(last["closed"] and not last["next_phase"] and last["state"]["closes"]==1 and
            last["receiver_sha256"]==sha(OLD/"data/receiver.json"),"RX05_RECEIPT")
    require(shutil.disk_usage(SITE).free>4*2**30,"SPACE")
    return sha(PERMIT)

def preflight():
    require(os.name=="nt" and SITE.drive=="F:" and not SESSION.exists() and not (SITE/"cancel").exists()
            and len(sys.argv)==1 and sys.flags.isolated and sys.dont_write_bytecode,"WINDOWS_ONCE_ONLY")
    return verify()
