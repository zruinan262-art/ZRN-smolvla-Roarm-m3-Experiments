"""本机 10 秒并发演练。只使用历史虚拟字节和内存帧事件，绝无硬件。"""
from pathlib import Path
import time
import threading
import tempfile
from timeline import SITE,SYN,Frames,PERIOD,put,timestamped_grid,need
from receive import Stamp,Link,run_passive
from offline import START,Fake,blocks


class Player(Fake):
    def __init__(self,ref):
        super().__init__()
        self.ref=ref
        self.items=list(reversed(blocks()))

    def read(self,h):
        if self.items and time.monotonic_ns()-self.ref.start>=self.items[-1][0]-START:
            return self.items.pop()[1]
        return b""


def rehearsal():
    dst=Path(tempfile.mkdtemp(prefix="SYNTHETIC_TEST-clock-",dir=SITE/"offline"))
    link=Link(SYN,Stamp())
    dev=Player(link)
    output=[]
    job=threading.Thread(target=lambda:output.append(run_passive(dev,dst,link,lambda:None)))
    job.start()
    while link.start is None and not link.done.is_set():
        time.sleep(.001)
    need(link.start is not None,"NO_START")
    frames=Frames(SYN,"MOCK_NS",link.start,lambda k,meta,event:None)
    n=0
    while not link.done.is_set() and n<300:
        due=link.start+16_666_667+round(n*1e9/30)
        wait=(due-time.monotonic_ns())/1e9
        if wait>0:
            time.sleep(wait)
        ts=time.monotonic_ns()
        frames.add(None,(n+1,min(due,ts),ts,time.time_ns()))
        n+=1
    job.join()
    frames.commit()
    rec=output[0][0]
    need(rec["full_window"] and rec["closed"] and not rec["faults"] and rec["application_tx_bytes"]==0,
         "EARLY_EXIT")
    data=timestamped_grid(SYN,"MOCK_NS",link.start,link.stop,frames.all,link.states,ended=True)
    data.update(real_camera=False,serial_handles=0,host="WSL_MEMORY_ONLY",anchors=link.anchors)
    put(dst/"result.json",data)
    print(dst, {k:data[k] for k in ("source_frames","saved_frames","duration_ms","packet_hz","arrival_pairs",
        "verified_pairs","gap_p95_ms","grid_outliers","serial_handles")})


if __name__=="__main__":
    rehearsal()
