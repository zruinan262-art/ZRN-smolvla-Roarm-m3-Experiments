"""本机模拟，串口只使用 LoopDevice。"""
import whole, test_fix, tempfile, threading, time
from test_fix import Fake, LoopDevice, patch
from sync_control import DragSync, DragObservation, e, MS, port, joint, schedule_candidate
raw=(whole.record_m2.SOURCE/"data/rx06-probe.jpg").read_bytes()
def feed(seq,v):
    n=time.monotonic_ns()
    return dict(seq=n//(65*MS),age=(n%(65*MS))/MS,utc_ms=0),raw
def check(bad):
    root=whole.Path(tempfile.mkdtemp(dir=whole.ROOT/"checks"))
    x=DragSync(root,feed)
    x.path.mkdir()
    x.frames=[]
    x.phase="connecting"
    x.visible=time.monotonic()
    dev=LoopDevice(None)
    x.trial=DragObservation(dev,e.SYN,e.Stamp(),time.sleep,x.guard,lambda:None)
    orig=test_fix.packet
    def packet(n,i):
        with patch.dict(test_fix.TEST,{**dict.fromkeys(joint.TORQUE,0),"torswitchB":int(i==bad),"x":100+30*i}):
            return orig(n,i)
    with patch.object(test_fix,"packet",packet),patch.object(Fake,"send105",LoopDevice.make_write),patch.object(port,"Reader",schedule_candidate.DeadlineReader),patch.object(joint,"QUIET_NS",100*MS):
        worker=threading.Thread(target=x.execute)
        worker.start()
        while worker.is_alive():
            x.decorate({"seq":0},True)
            if len(x.trial.burst)>=6 and x.phase=="recording":x.command("stop")
            time.sleep(.03)
    print(x.phase,x.reason,len(dev.tx))
    assert dev.opens==dev.closes==1
    if bad is not None:assert x.phase=="fault" and len(dev.tx)==bad+1 and 'TORQUE' in x.reason
    else:assert x.phase=="saved" and x.paired>=4
for index in (0,3,None):check(index)
