import whole, time,tempfile,threading
from sync_control import *
from test_fix import LoopDevice,Fake,patch
raw=(whole.record_m2.SOURCE/"data/rx06-probe.jpg").read_bytes()
def fake(seq,v):
    n=time.monotonic_ns()
    return dict(seq=n//(75*MS),age=(n%(75*MS))/MS,utc_ms=0),raw
def check(problem):
    root=whole.Path(tempfile.mkdtemp(dir=whole.ROOT/"checks"))
    x=Sync(root,fake)
    x.path.mkdir()
    x.frames=[]
    x.phase="connecting"
    x.visible=time.monotonic()
    for op in ("release","restore","start","torque"):
        try:x.command(op)
        except RuntimeError:pass
        else:raise AssertionError(op)
    dev=LoopDevice(problem)
    x.trial=Observation(dev,e.SYN,e.Stamp(),time.sleep,x.guard,lambda:None)
    with patch.object(Fake,"send105",LoopDevice.make_write),patch.object(port,"Reader",schedule_candidate.DeadlineReader),patch.object(joint,"QUIET_NS",100*MS):
        worker=threading.Thread(target=x.execute)
        worker.start()
        while worker.is_alive():
            meta={"seq":0}
            x.decorate(meta,True)
            if len(x.trial.burst)>=6 and x.phase=="recording":x.command("stop")
            time.sleep(.04)
        print(x.status(),dev.opens,dev.closes)
        assert dev.opens==dev.closes==1
        if problem:assert x.phase=="fault" and len(dev.tx)==1
        else:assert x.phase=="saved" and x.paired>=4
check("torque")
check(None)
