"""虚拟画面验证启停、重复点击、超过五秒及保存；不接触设备。"""
import tempfile
from whole import *
import whole
from buttons import CameraLog
folder=Path(tempfile.mkdtemp(dir=ROOT/"checks"))
calls=[]
raw=(station.SOURCE/"data/rx06-probe.jpg").read_bytes()
def fake(seq,visible):
    calls.append(seq)
    return dict(seq=len(calls),utc_ms=time.time_ns()//MS,age=0,roi=[560,4,1328,1055]),raw
r=CameraLog(folder,fake)
for op in ("release","restore","torque","stop","save"):
    try:r.command(op)
    except RuntimeError:pass
    else:raise AssertionError(op)
r.command("start")
try:r.command("start")
except RuntimeError:pass
else:raise AssertionError("duplicate")
time.sleep(5.22)
assert r.status()["phase"]=="recording"
r.command("stop")
d=r.path
assert r.phase=="saved" and r.count>24
rows=(d/"frames.jsonl").read_text().splitlines()
assert len(rows)==len(list(d.glob("*.jpg")))==r.count
assert e.read(d/"summary.json")["kind"]=="CAMERA_ONLY"
r.command("start")
time.sleep(.22)
r.command("stop")
assert r.path!=d and r.count and r.status()["ready"]
print("OK",len(rows),r.status())
