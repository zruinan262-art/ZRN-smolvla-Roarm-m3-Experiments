"""仅虚拟串口和历史合成图像。相同调度边界、数据负载与等待模型验证修正前后表现。"""
import time,threading,json,sys
from unittest.mock import patch
from experiment import *
from test_fix import LoopDevice,Fake
from schedule_candidate import DeadlineReader,DeadlineTrial
from reader import Reader,StreamTrial
import bench,joint
from evidence import distribution

class Delayed(LoopDevice):
    candidate=False
    def __init__(self,problem=None):
        super().__init__(problem)
        self.trial=(DeadlineTrial if self.candidate else StreamTrial)(self,SYN,Stamp(),time.sleep,lambda:None,lambda:None)
        self.ticks=0
        self.held=[]
    def start_reader(self,h):
        self.reader=(DeadlineReader if self.candidate else Reader)(self,h,self.trial.now)
        self.reader.thread.start()
    def read(self,h):
        if self.pending:return super().read(h)
        # 受控等待，不声称复现 USB 驱动。最长约 32 ms 来自本次观测，其余为压力场景。
        self.ticks+=1
        time.sleep(.031 if self.ticks%17==0 else .0155)
        return b""
    def close(self,h):
        self.held.extend(self.tx)
        super().close(h)
        assert self.opens==self.closes==1 and all(b-a>=94_900_000 for a,b in zip(self.tx,self.tx[1:]))

class Candidate(Delayed):
    candidate=True

def simulate(cls):
    # 复用原联合演练，与真实归档完全隔离。模拟不写回原来的 load.json。
    import cv2,numpy as np
    from pair import Buffer,slots,point
    from evidence import describe
    from capture08 import VisualGuard
    folder=PREV/"checks/SYNTHETIC_TEST-a_ghb0kh/input"
    assert read(folder/"receiver.json")["kind"]==SYN
    jpgs=[p.read_bytes() for p in sorted((folder/"source").glob("*.jpg"))[:12]]
    d=cls();t=d.trial;buf=Buffer(t)
    cv2.setNumThreads(1)
    model=Model(read(RX05/"checks/model.json"))
    result=[];count=0;rendered=0
    g=VisualGuard()
    with patch.object(Fake,"send105",LoopDevice.make_write):
        th=threading.Thread(target=lambda:result.append(t.run()))
        start=time.monotonic_ns()
        th.start()
        while th.is_alive():
            count+=1
            time.sleep(max(0,(start+count*10**9//30-time.monotonic_ns())/1e9))
            n=time.monotonic_ns()
            jpg=jpgs[count%len(jpgs)]
            g.update(jpg,False)
            img=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_COLOR)
            z=buf.step(dict(camera_ns=n,seq=count,n=len(jpg)),jpg)
            if z:
                ok,_=cv2.imencode(".jpg",img[4:1059,560:1888])
                assert ok
                if z[2]:
                    json.dumps(point(z[2],model,10,z[3]))
                    rendered+=1
        th.join()
    log=result[0]
    assert log["closed"] and not log["reason"] and not d.reader.thread.is_alive(),log["reason"]
    table=slots(log,buf.frames)
    s=describe(log,buf.frames,table)
    for k in ("rx_hz","burst_sent","burst_valid","pairs","tx_intervals_ms","tx_lateness_ms","frames","abs_jitter_ms"):
        print(cls.__name__,k,s[k],flush=True)
    return dict(variant=cls.__name__,kind=SYN,real_opens=0,real_queries=0,simulated_reader_stall_ms=[15.5,31],
           rendered=rendered,scheduled_poll_count=getattr(d.reader,"guarded_polls",0),
           **{k:s[k] for k in ("rx_hz","burst_sent","burst_valid","pairs","tx_intervals_ms","tx_lateness_ms",
               "frames","abs_jitter_ms","skipped","latency_ms")})
def negative():
    tests=[]
    with patch.object(joint,"QUIET_NS",10*MS),patch.object(Fake,"send105",LoopDevice.make_write):
        for case in ("overrun","cut","timeout","reset","error_17","torque"):
            dev=Candidate(case)
            result=dev.trial.run()
            assert result["reason"] and result["closed"] and not dev.reader.thread.is_alive()
            assert dev.sent==(18 if case=="error_17" else 1)
            tests.append((case,result["reason"],dev.sent))
    return tests
if __name__=="__main__":
    assert os.name!="nt" and read(SESSION/"finished.json")["closed"]
    results=[simulate(cls) for cls in (Delayed,Candidate)]
    put(CHECK/"schedule-sim.json",dict(kind=SYN,actual_queries=0,actual_opens=0,variants=results,faults=negative()))
