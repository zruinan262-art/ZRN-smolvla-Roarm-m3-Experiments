"""定点验证入口、关口故障、串口交接、相机编码与中文界面，全部离线。"""
import ast,runpy,time
from unittest.mock import patch
from experiment import *
import runfix,launch_once,authfix
from test_fix import LoopDevice,Fake,Tape,packet,matrix,failures,joint
from port import Host,READ_MODE
from reader import Reader
from inspect_fragment import inspect as inspect_bytes
from types import SimpleNamespace

def tested():
    assert os.name!="nt" and not SESSION.exists()
    assert read(CHECK/"ui-sim/browser.json")["err"]==[]
    assert read(CHECK/"matrix.json")["dimensions"]==matrix()["dimensions"]
    assert [list(x) for x in failures()]==read(CHECK/"matrix.json")["threaded_faults"]
    assert authfix.original()==read(PREV/"checks/prepared.json")
    runfix.handover()
    text=runfix.live()
    assert b'id="rads"' in text and b'id="rtt"' in text
    assert READ_MODE==(0xffffffff,0xffffffff,2,0,70)
    # 合成驱动返回 COMMPROP 的公开字段布局，与实际传入的 DWORD 数组视图比对。
    import struct,ctypes
    def props(h,p):
        raw=struct.pack("<HH7IHH4I",64,1,1,0,16384,131072,0,0,0,0,0,0,0,4096,65536)
        ctypes.memmove(p,raw,len(raw))
        return True
    assert Host.capacities(SimpleNamespace(properties=props),7)==dict(
        available=True,length=64,max_tx=16384,max_rx=131072,current_tx=4096,current_rx=65536)
    names=[]
    for file in [HOME/x for x in ("port.py","runfix.py","reader.py","launch_once.py")]+[LEGACY/"native.py",LEGACY/"joint.py"]:
        tree=ast.parse(file.read_text())
        names.extend(z.func.attr for z in ast.walk(tree) if isinstance(z,ast.Call) and isinstance(z.func,ast.Attribute))
    assert not set(names)&{"SetCommState","PurgeComm","EscapeCommFunction","reset_input_buffer","setDTR","setRTS"}
    assert names.count("_send")==names.count("open_fixed")==1 and WIRE==b'{"T":105}\n'
    checks={}
    with patch.object(joint,"QUIET_NS",10*MS),patch.object(Fake,"send105",LoopDevice.make_write):
        for label in ("cancel","lines","identity","busy","before_tx","boot","closing","post_256"):
            d=LoopDevice()
            if label in ("identity","lines","busy"):d.bad=label
            if label=="cancel":d.trial.abort.set()
            if label=="before_tx":d.queues=lambda h:dict(errors=2 if d.reader.paused.is_set() else 0,tx_pending=0,rx_pending=0)
            if label=="boot":d.pending=[(0,b"rst:0x1\r\n")]
            if label=="post_256":d.queues=lambda h:dict(errors=2 if len(d.reader.raw)>=311 else 0,tx_pending=0,rx_pending=0)
            if label=="closing":
                d.problem="timeout"
                d.queues=lambda h:dict(errors=2 if not d.reader.thread.is_alive() else 0,tx_pending=0,rx_pending=0)
            result=d.trial.run()
            assert d.sent==(1 if label in ("lines","closing","post_256") else 0),label
            assert d.opens<=1 and d.closes==int(result["opened"]) and not result["accepted"] and result["reason"]
            assert not hasattr(d,"reader") or not d.reader.thread.is_alive()
            if label in ("before_tx","post_256","closing"):assert result["serial_errors"][0]["errors"]==2
            if label=="post_256":
                assert len(d.trial.raw)==311 and result["quarantine_offset"]==256 and not inspect_bytes(d.trial.raw)["valid"]
            checks[label]=[result["reason"],d.sent,result["closed"]]
            try:d.trial.run()
            except RuntimeError as e:assert str(e)=="RUN_ONCE"
            else:raise AssertionError("reopened")
    return dict(kind=SYN,opens_real=0,queries_real=0,offline_ui=sha(CHECK/"ui-sim/browser.json"),
                boundary_tests=checks,wire=WIRE.decode("ascii"),layout_checked=True,post_256_rejected=True)
if __name__=="__main__":
    summary=tested()
    print(summary)
    put(CHECK/"extra.json",summary)
