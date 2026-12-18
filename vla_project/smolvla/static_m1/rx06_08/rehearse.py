"""全离线模拟窗口，图像及状态均来自测试数据。与实测分目录。"""
from test_trial import simulate,msg
from joint import *
from pair import Buffer
from evidence import derived
from desk08 import live
import jpeg_transport as jt
import tempfile
def rehearse():
    dev,log=simulate(answer=lambda i:msg(b=.02+.001*math.sin(i/6),tB=i%11))
    base=Path(tempfile.mkdtemp(prefix="SYNTHETIC_TEST-",dir=CHECK))
    print(base,flush=True)
    data=base/"input"
    report=base/"derived"
    data.mkdir();report.mkdir()
    (data/"source").mkdir()
    put(data/"receiver.json",log)
    put(data/"model.json",read(RX05/"checks/model.json"))
    frames=[]
    buffer=Buffer(dev.trial)
    for k in range(100):
        img,meta=jt.read_packet(RX05/"offline/SYNTHETIC_TEST-urdjco8q/frames"/f"{k:04}.jpgbox")
        require(meta["kind"]==SYN,"SYN_ONLY")
        t=log["start_ns"]+k*PERIOD+(40+k%32)*MS
        d=dict(camera_ns=t,camera_utc_ns=t,seq=k+1,read_ns=t,n=len(img))
        frames.append(d)
        create(data/"source"/f'{k+1:06}.jpg',img)
        buffer.step(d,img)
    put(data/"camera.json",frames)
    s,sync,_=derived(data,report)
    require(buffer.matched==99 and s["pairs"]["50"]==100 and s["queries"]==101,"OFFLINE")
    create(base/"live.test.txt",live())
    print(s["pairs"],len(sync),s["rx_hz"])
if __name__=="__main__":rehearse()
