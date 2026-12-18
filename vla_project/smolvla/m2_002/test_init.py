"""只用模拟传输，验证 Web INIT 与卸力命令隔离。"""
import whole, tempfile, time, json
from release_once import Init, INIT, STEP, joint, e, MS
from test_fix import LoopDevice, Fake, patch
from test_trial import msg
assert json.loads(INIT)==dict(T=102,base=0,shoulder=0,elbow=1.5707965,wrist=0,roll=0,hand=3.1415926,spd=0,acc=10)
def check(case):
    path=whole.Path(tempfile.mkdtemp(dir=whole.ROOT/"checks"))
    dev=LoopDevice(None)
    sent=[]
    dev.init_once=lambda h:sent.append(INIT)
    x=Init(dev,e.SYN,path,lambda:None,lambda row:case!="cancel",lambda text:None)
    def answer(d,h):
        d.tx.append(time.monotonic_ns())
        q=list(x.target if sent else x.initial["wire_rad"])
        if case=="moved" and len(d.tx)==2:q[0]+=5*STEP
        if case=="unknown":q[1]=0
        flags=dict.fromkeys(joint.TORQUE,int(bool(sent)))
        if case=="mixed":flags["torswitchB"]=1
        raw=msg(**dict(zip(joint.FIELDS,q)),**flags)
        d.pending.append((time.monotonic_ns()+20*MS,raw))
        return len(joint.WIRE)
    with patch("release_once.READBACK_MS",100),patch.object(Fake,"send105",answer),patch.object(joint,"QUIET_NS",30*MS):
        x.run_once()
    print(case,x.result)
    assert dev.opens==dev.closes==1 and sent==([INIT] if case=="ok" else [])
    assert (x.receipt["reason"] is None)==(case=="ok")
    assert x.receipt["motion_commands"]==len(sent) and x.receipt["torque_commands"]==0
for case in ["mixed","unknown","moved","cancel","ok"]:check(case)
