"""本轮许可仅绑定固定的实验目录，不能复用 RX06–08 的许可或回收开口次数。"""
import os,sys,shutil
from experiment import (HOME,ID,SITE,SESSION,CHECK,PLAN,PERMIT,PREV,PREV_DIGEST,
                        REAL,WIRE,OLD,rx,sha,require,read,put,check_config)
from permit import fingerprints as original,scope as previous_scope

def inputs():
    legacy=original()
    require(legacy==read(PREV/"checks/prepared.json"),"LEGACY_CHANGED")
    require(sha(OLD/"data/receiver.json")==PREV_DIGEST==read(OLD/"finished.json")["receiver_sha256"]
            and read(OLD/"finished.json")["closed"] and read(OLD/"handle.json")["serial_errors"][0]["errors"]==2,
            "RX06_EVIDENCE")
    require(legacy["dll_sha256"]=="4289fdbc0c73d017e7b673f0785a188f7a62847ef1b8121aa7ad328ddd333710","CAMERA_DIGEST")
    check_config()
    m=read(CHECK/"metadata.json")
    require(m["port"]["com"]=="COM4" and m["port"]["status"]=="OK" and m["serial_opens"]==0 and
        not m["status"]["possible_clients"] and m["port"]["instance_match"] and m["status"]["service"]["Started"],
        "IDENTITY_OR_CLIENT")
    load=read(CHECK/"load.json")
    matrix=read(CHECK/"matrix.json")
    require(load["actual_opens"]==0 and load["sim_queries"]==load["accepted"]==101 and load["rx07"]
        and load["slots"]==100 and len(matrix["dimensions"])==30 and len(matrix["threaded_faults"])==9
        and all(v["pass_count"]==12 for v in matrix["dimensions"]),"OFFLINE_GATE")
    sources=("authfix.py","experiment.py","reader.py","port.py","device_status.py","livefix.py",
             "runfix.py","launch_once.py","test_fix.py","bench.py","extra_tests.py")
    return dict(id=ID,files={p:sha(HOME/p) for p in sources},old_sha256=sha(PREV/"checks/prepared.json"),
                fragment_code_sha256=sha(HOME.parent/"rx06_08/inspect_fragment.py"),
                checks={k:sha(CHECK/k) for k in ("matrix.json","metadata.json","load.json","extra.json")})

def scope():
    return dict(previous_scope(),id=ID,kind=REAL,scope="ONE_CONNECTION_AFTER_RX06_FIX",
        previous_fault_reviewed=True,site_reconfirmed=True,allow_host_buffer_request=True)

def verify():
    ticket=read(PERMIT)
    require(all(type(ticket.get(k)) is type(v) and ticket[k]==v for k,v in scope().items()),"AUTHORIZATION")
    require(ticket["plan_sha256"]==sha(PLAN) and read(PLAN)==inputs(),"PLAN_DRIFT")
    require(shutil.disk_usage(SITE).free>4*2**30 and not (SITE/"cancel").exists(),"SPACE_OR_CANCEL")
    return sha(PERMIT)

def preflight():
    require(os.name=="nt" and SITE.drive=="F:" and not SESSION.exists() and len(sys.argv)==1
            and sys.flags.isolated and sys.dont_write_bytecode,"ONE_WINDOWS_RUN")
    return verify()
