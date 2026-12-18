"""短时联合负载。模拟相机 JPEG 和协议，按实际墙钟并行解码、ROI、界面与接收。"""
from experiment import *
from test_fix import LoopDevice,Fake,patch
from pair import Buffer,slots,point
import time,threading,json
import numpy as np
import cv2
from evidence import describe
from capture08 import VisualGuard

def exercise():
    frames_dir=PREV/"checks/SYNTHETIC_TEST-a_ghb0kh/input"
    require(read(frames_dir/"receiver.json")["kind"]==SYN,"FIXTURE_ONLY")
    imgs=[p.read_bytes() for p in sorted((frames_dir/"source").glob("*.jpg"))[:12]]
    model=Model(read(RX05/"checks/model.json"))
    d=LoopDevice()
    t=d.trial
    buf=Buffer(t)
    g=VisualGuard()
    cv2.setNumThreads(1)
    results=[]
    outputs=0
    work_start=time.monotonic_ns()
    with patch.object(Fake,"send105",LoopDevice.make_write):
        w=threading.Thread(target=lambda:results.append(t.run()))
        w.start()
        seq=0
        while w.is_alive():
            due=work_start+int((seq+1)*1e9/30)
            rest=due-time.monotonic_ns()
            if rest>0:time.sleep(rest/1e9)
            now=time.monotonic_ns()
            seq+=1
            jpg=imgs[seq%len(imgs)]
            img=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_COLOR)
            assert img.shape==(1080,1920,3)
            g.update(jpg,False)
            sample=buf.step(dict(camera_ns=now,camera_utc_ns=time.time_ns(),seq=seq,n=len(jpg),read_ns=now),jpg)
            if sample:
                f,j,state,lag=sample
                if state:
                    json.dumps(point(state,model,10,lag))
                    outputs+=1
                ok,_=cv2.imencode(".jpg",img[4:1059,560:1888])
                assert ok
        w.join()
    log=results[0]
    table=slots(log,buf.frames)
    s=describe(log,buf.frames,table)
    diag=log["reader"]
    out=dict(kind=SYN,rx06=log["rx06_pass"],rx07=log["rx07_complete"],stop_reason=log["reason"],
       actual_opens=0,actual_queries=0,sim_opens=d.opens,sim_closes=d.closes,sim_queries=d.sent,
       images=seq,slots=s["frames"],feedback_hz=s["rx_hz"],pairs=s["pairs"],rendered=outputs,
       latency=s["latency_ms"],jitter=s["abs_jitter_ms"],max_read_gap_ns=diag["max_read_gap_ns"],
       max_inbox=diag["max_inbox"],accepted=log["accepted"],receiver_alive=d.reader.thread.is_alive())
    print(json.dumps(out),flush=True)
    assert log["reason"] is None and log["rx07_complete"] and log["closed"]
    assert log["accepted"]==101 and s["frames"]==100 and s["pairs"]["50"]>=90
    assert not out["receiver_alive"] and d.opens==d.closes==1 and d.sent==101
    assert len({x['camera']['seq'] for x in table})==100
    assert not any(x["action"] or x["training_eligible"] or x["physical_sync_ms"] is not None for x in table)
    put(CHECK/"load.json",out)
if __name__=="__main__":exercise()
