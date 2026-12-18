"""本轮一次性 5 Hz 入口配置。绑定用户确认的 USB 接口，不改动历史程序或原 DLL。"""
from setup_mvp import *
from experiment import read,sha,REAL
import authfix as prior
import native,reader,shutil
ID="M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001"
OLD=SITE.parent/"rx07-fix-001-20261218T032135Z/one-connection"
SESSION=SITE/"one-connection"
DATA=SESSION/"data"
PLAN=CHECK/"verified.json"
PERMIT=SITE/"onsite.json"
CAM="0883a3cbb335995df07ef56470432501904e00b284361e5f989e879082cbb60d"
def inputs():
    require(prior.inputs()==read(prior.PLAN),"RX06_SOURCE")
    require(read(OLD/"finished.json")["closed"] and read(OLD/"current.json")["stage"]=="STOPPED","OLD_OWNER")
    m=read(CHECK/"metadata.json")
    require(m["port"]["instance_match"] and m["port"]["com"]=="COM4" and m["port"]["status"]=="OK"
            and m["port"]["vid_pid"]=="10C4:EA60" and not m["status"]["possible_clients"]
            and m["status"]["driver"][0]["IsSigned"] and m["roi"]==list(e.ACTIVE_XYWH),"IDENTITY")
    require(m["camera"]["sha"]==CAM and sha(CHECK/"rx08-camera.dll")==
        "82ace01ce46f3b24665a202247d2ef5f23ff31d94d88194f0a00891889041b1e","CAMERA_BUILD")
    s=read(CHECK/"simulation.json")
    require(s["burst_sent"]==s["burst_valid"]==s["frames"]==25 and s["pairs"]["100"]>=23
        and s["real_opens"]==0,"SIM")
    return dict(id=ID,prior=sha(prior.PLAN),schedule=sha(e.HOME/"schedule_candidate.py"),
        files={p:sha(ROOT/p) for p in ("setup_mvp.py","session_mvp.py","start_mvp.py","capture_mvp.py",
                                     "offline.py","metadata.py","build_camera_mvp.py")},
        checks={p:sha(CHECK/p) for p in ("metadata.json","simulation.json","rx08-camera.dll")})

def scope():
    return dict(prior.scope(),id=ID,scope="MVP_FINAL_STATIC_ONCE",max_burst=25,max_writes=26,
                hz=5,duration_s=5,camera_path_sha256=CAM)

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

class StaticTrial(Scheduled):
    def __init__(self,dev,kind,*args):
        require(kind==REAL and os.name=="nt" and type(dev) is LimitedHost,"DEVICE")
        verify()
        reader.StreamTrial.__init__(self,dev,kind,*args)
        self.trace=[]

def store_run(path,doc):
    if path==DATA/"attempt.json":
        doc.update(max_queries=26,hz=5,duration_s=5)
    put(path,doc)

reader.ID=runfix.ID=pair.ID=evidence.ID=ID
native.CHECK=port.CHECK=CHECK
runfix.SITE,runfix.SESSION,runfix.DATA,runfix.OLD=SITE,SESSION,DATA,OLD
runfix.CAM_SHA=CAM
port.Reader=schedule_candidate.DeadlineReader
runfix.Host,runfix.StreamTrial=LimitedHost,StaticTrial
runfix.preflight,runfix.verify,runfix.put,runfix.live=preflight,verify,store_run,live
