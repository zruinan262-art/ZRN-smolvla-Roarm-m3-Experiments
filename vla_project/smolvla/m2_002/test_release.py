"""仅在模拟传输上执行。"""
import whole
from release_once import *
from test_fix import LoopDevice,Fake,patch
from test_trial import msg
import tempfile
from pathlib import Path

def test(problem):
    initial=joint.status_line((whole.ROOT.parent/"M2-004/raw.bin").read_bytes(),1)
    folder=Path(tempfile.mkdtemp(dir=whole.ROOT/"checks"))
    class Device(LoopDevice):
        def __init__(self):
            super().__init__()
            self.writes=[]
        def inventory(self):
            return dict(super().inventory(),instance_match=problem!="identity")
        def release_once(self,h):
            self.writes.append("off")
    def answer(dev,h):
        dev.tx.append(time.monotonic_ns())
        angles=dict(zip(joint.FIELDS,TARGET))
        if problem in ("extended","drift","mixed","voltage","not_on","stuck"):
            angles=dict(zip(joint.FIELDS,initial["wire_rad"]))
            if dev.writes and problem!="stuck":angles=dict(zip(joint.FIELDS,TARGET))
        if problem=="drift" and len(dev.tx)==2:angles["b"]+=3*STEP
        if problem=="voltage":angles["v"]=500
        if problem=="not_on":angles["torswitchG"]=0
        if problem=="position" or (problem=="shift" and len(dev.tx)==2):angles["s"]=0
        if dev.writes:angles.update({k:0 for k in joint.TORQUE})
        if problem=="mixed" and dev.writes:angles["torswitchG"]=1
        raw=msg(**angles)
        if problem=="bad":raw=b'{}\n'
        if problem!="lost" or not dev.writes:dev.pending.append((time.monotonic_ns()+20*MS,raw))
        return len(joint.WIRE)
    dev=Device()
    trial=Release(dev,e.SYN,folder,lambda:None,lambda row:problem!="cancel",lambda text:None)
    with patch("release_once.READBACK_MS",120,create=True),patch.object(Fake,"send105",answer),patch.object(joint,"QUIET_NS",30*MS):
        trial.run_once()
        try:trial.run_once()
        except RuntimeError:pass
        else:raise AssertionError("duplicate")
    print(problem,trial.result,dev.opens,dev.closes,dev.writes)
    assert dev.opens==dev.closes==int(problem!="identity")
    assert len(dev.writes)==int(problem in ("lost","ok","extended","mixed","stuck"))
    if problem in ("ok","extended","stuck"):assert trial.after["torque"]==[0]*6
    elif problem=="mixed":assert trial.after["torque"][-1]==1
    else:assert trial.after is None
    if problem=="stuck":assert "终点" in trial.result
    if problem=="mixed":assert "仍有扭矩开启" in trial.result
for problem in ("extended","identity","bad","position","cancel","shift","lost","ok","drift","mixed","voltage","not_on","stuck"):test(problem)
