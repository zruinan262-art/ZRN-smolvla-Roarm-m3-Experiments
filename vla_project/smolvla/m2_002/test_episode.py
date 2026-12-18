"""M2-006 模拟设备回归，写入 checks，绝不打开 COM。"""
import whole as w, tempfile, time, threading, test_fix
from test_fix import Fake, LoopDevice, patch
from sync_control import Episode, Continuous, e, MS, joint, port, schedule_candidate
root=w.Path(tempfile.mkdtemp(dir=w.ROOT/"checks"))
raw=(w.record_m2.SOURCE/"data/rx06-probe.jpg").read_bytes()
def feed(seq,v):
    n=time.monotonic_ns()
    return dict(seq=n//(65*MS),age=(n%(65*MS))/MS,utc_ms=0),raw
x=Episode(root,feed)
x.visible=time.monotonic()
try:x.command("start")
except RuntimeError:pass
else:raise AssertionError("未经本次卸力即连接")
x.path.mkdir()
x.frames=[]
x.phase="connecting"
dev=LoopDevice(None)
x.trial=Continuous(dev,e.SYN,e.Stamp(),time.sleep,x.guard,lambda:None)
orig=test_fix.packet
def packet(n,i):
    with patch.dict(test_fix.TEST,dict.fromkeys(joint.TORQUE,0)):
        return orig(n,i)
with patch.object(test_fix,"packet",packet),patch.object(Fake,"send105",LoopDevice.make_write),patch.object(port,"Reader",schedule_candidate.DeadlineReader),patch.object(joint,"QUIET_NS",100*MS):
    worker=threading.Thread(target=x.execute)
    worker.start()
    while worker.is_alive():
        x.decorate({"seq":0},True)
        if len(x.trial.burst)>=104 and x.phase=="recording":x.command("stop")
        time.sleep(.02)
print(x.path,x.status())
assert x.phase=="saved" and len(dev.tx)==105 and dev.opens==dev.closes==1
s=e.read(x.path/"summary.json")
assert s["states"]==104 and s["paired"]>90 and s["kind"]==e.SYN
assert x.status()["review"] and (x.path/"review.html").exists()
