"""仅虚拟设备。先拒绝超额发送及异常样本，再短测。"""
from setup_mvp import *
from types import SimpleNamespace
import test_schedule as test
assert os.name!="nt" and __debug__ and not (SITE/"onsite.json").exists() and not (SITE/"one-connection").exists()
try:LimitedHost.send105(SimpleNamespace(_calls=26),None)
except RuntimeError as ex:assert str(ex)=="LIMIT_26"
else:raise AssertionError("27TH")
for ns,ok in [(100000001,False),(100000000,True)]:
    s=pair.choose(0,0,200000000,[dict(camera_ns=ns)],dict(tx_ns=0,rx_ns=0,index=1,slot=0))
    assert (s["paired_index"]==1)==ok
assert "5 秒 · 5 Hz" in live().decode()
test.DeadlineTrial=Scheduled
previous=evidence.describe
def describe(log,frames,table):
    assert log["closed"] and not log["reason"] and not log["serial_errors"]
    assert log["completed_writes"]==26 and log["stop_ns"]-log["start_ns"]==5000*MS
    stats=previous(log,frames,table)
    stats["pairs"]["100"]=sum(s["paired_index"] is not None for s in table)
    ts=[r["rx_ns"] for r in log["requests"][1:]]
    stats["abs_jitter_ms"]=evidence.distribution([abs(b-a-200*MS)/MS for a,b in zip(ts,ts[1:])])
    return stats
evidence.describe=describe
s=test.simulate(test.Candidate)
assert s["burst_sent"]==s["burst_valid"]==25 and s["frames"]==25
put(CHECK/"simulation.json",s)
