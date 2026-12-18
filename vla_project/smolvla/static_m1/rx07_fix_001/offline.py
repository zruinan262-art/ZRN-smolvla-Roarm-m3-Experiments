"""只走虚拟设备。先验证拒绝路径，再模拟 10 秒联合采集。"""
from setup07 import *
import test_schedule as test
assert os.name!="nt" and not PERMIT.exists() and not SESSION.exists()
try:verify()
except FileNotFoundError as err:assert Path(err.filename)==PERMIT
else:raise AssertionError("NO_TICKET")
try:Scheduled(None,REAL)
except RuntimeError:pass
else:raise AssertionError("NO_DEVICE")
assert b"RX07-FIX-001" in runfix.live()
test.DeadlineTrial=Scheduled
faults=test.negative()
s=test.simulate(test.Candidate)
put(CHECK/"simulation.json",dict(s,faults=faults))
