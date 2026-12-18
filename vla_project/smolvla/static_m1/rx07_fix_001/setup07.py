"""只为本进程绑定新目录，旧实验代码与凭据保持原状。"""
import os,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"rx06_fix_001"))
import experiment as e
from experiment import read,put,sha,require,REAL,SYN
import authfix as prior
ID=e.ID="M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001"
OLD=e.OLD=e.SESSION
SITE=e.SITE=e.BASE/"static/rx07-fix-001-20261218T032135Z"
CHECK=e.CHECK=SITE/"checks"
SESSION=e.SESSION=SITE/"one-connection"
DATA=e.DATA=SESSION/"data"
PLAN=e.PLAN=CHECK/"verified.json"
PERMIT=e.PERMIT=SITE/"onsite.json"
from schedule_candidate import DeadlineReader,DeadlineTrial
from reader import StreamTrial
import port,runfix,livefix
def inputs():
    require(prior.inputs()==read(prior.PLAN),"RX06_SOURCE")
    require(read(OLD/"finished.json")["closed"] and read(OLD/"current.json")["stage"]=="STOPPED","OLD_OWNER")
    m=read(CHECK/"metadata.json")
    require(m["port"]["instance_match"] and m["port"]["com"]=="COM4" and m["port"]["status"]=="OK"
            and m["port"]["vid_pid"]=="10C4:EA60" and not m["status"]["possible_clients"]
            and m["status"]["driver"][0]["IsSigned"] and m["roi"]==list(e.ACTIVE_XYWH),"IDENTITY")
    s=read(CHECK/"simulation.json")
    require(s["burst_sent"]==s["burst_valid"]==100 and len(s["faults"])==6 and s["real_opens"]==0,"SIM")
    return dict(id=ID,prior=sha(prior.PLAN),schedule=sha(e.HOME/"schedule_candidate.py"),
        files={p:sha(ROOT/p) for p in ("setup07.py","start07.py","capture07.py","offline.py","metadata.py")},
        checks={p:sha(CHECK/p) for p in ("metadata.json","simulation.json")})

def scope():
    return dict(prior.scope(),id=ID,scope="RX07_FIX_SINGLE_STATIC_CONNECTION")

def verify():
    a=read(PERMIT)
    require(all(type(a.get(k)) is type(v) and a[k]==v for k,v in scope().items()),"AUTHORIZATION")
    require(a["plan_sha256"]==sha(PLAN) and read(PLAN)==inputs(),"PLAN_DRIFT")
    require(shutil.disk_usage(SITE).free>4*2**30 and not (SITE/"cancel").exists(),"SPACE_OR_CANCEL")
    return sha(PERMIT)

def preflight():
    require(os.name=="nt" and SITE.drive=="F:" and not SESSION.exists() and len(sys.argv)==1
            and sys.flags.isolated and sys.dont_write_bytecode,"ONCE_ONLY")
    return verify()

class Scheduled(DeadlineTrial):
    """沿用候选的等待、交接与间隔控制。实机仅允许新授权和原有设备后端。"""
    def __init__(self,dev,kind,*args):
        if kind!=SYN:
            require(kind==REAL and os.name=="nt" and type(dev) is port.Host,"DEVICE")
            verify()
        StreamTrial.__init__(self,dev,kind,*args)
        self.trace=[]

def label(page):
    return page.replace(b"RX06-FIX-001",b"RX07-FIX-001").replace("接收结束，".encode(),"串口已关闭，关节数据已停止更新。".encode())

port.Reader=DeadlineReader
runfix.StreamTrial=Scheduled
runfix.preflight,runfix.verify=preflight,verify
runfix.live=lambda:label(livefix.live())
