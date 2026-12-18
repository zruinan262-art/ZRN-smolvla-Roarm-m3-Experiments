"""独立离线测试。只回放本项目模拟图像和虚拟字节，既不实例化原生驱动也不开口。"""
import time
import json
import random
import threading
import hashlib
import ast
from pathlib import Path
from unittest.mock import patch
from experiment import *
import joint
from test_trial import Fake,TEST,msg
from port import GuardedStream
from reader import Reader,StreamTrial
from pair import Buffer,slots
from evidence import describe

SIZES=(256,311,350,512,1024)
def packet(n,idx=0):
    # 字节长度包括 CRLF，使用合法的 JSON 空白来扩展到指定长度。
    x=dict(TEST,b=round(.013+idx%5*.0001,4))
    raw=json.dumps(x,separators=(',',':')).encode()
    assert len(raw)+2<=n
    return raw+b' '*(n-len(raw)-2)+b'\r\n'

def parts(data,seed):
    rng=random.Random(seed)
    i=0
    while i<len(data):
        n=64 if seed is None else rng.randint(1,112)
        yield data[i:i+n]
        i+=n

class Virtual:
    def __init__(self):
        self.t=90_000_000_000
    def now(self):return self.t
    def advance(self,dt):self.t+=int(dt*1e9)

class Tape(Fake):
    """只有测试数据。先走独立 Reader，再把各块按其到达时间送入正式状态机。"""
    def __init__(self,raw,seed=None,overrun=False):
        super().__init__()
        self.spec=raw
        self.pieces=list(parts(raw,seed))
        self.trigger=overrun
        self.clock=Virtual()
        self.diagnostics={}
        self.trial=StreamTrial(self,SYN,Stamp(self.clock.now,self.clock.now),self.clock.advance,lambda:None,lambda:None)
        self.reader=Reader(self,7,self.clock.now)
        self.trial.armed=True
        self.trial.phase="RX06"
        self.trial.receipt.update(open_ns=self.clock.now(),lines=self.query_driver(7,rx.GET_LINES))
        self.reader.hold=lambda:None
        self.reader.release=lambda:None

    def read(self,h):return self.pieces.pop(0) if self.pieces else b""
    def queues(self,h):
        return dict(errors=2 if self.trigger and len(self.reader.raw)>=256 else 0,rx_pending=0,tx_pending=0)
    def send105(self,h):
        self.tx.append(self.clock.now())
        return len(WIRE)

    def consume(self):
        # 只调整虚拟时钟和取块时机，不改变产品的查询/帧解析代码。
        take=self.reader.take
        def staged():
            if self.tx and self.pieces:
                self.clock.advance(.0001)
                self.reader.read_once()
            return take()
        self.reader.take=staged
        self.trial.exchange(7,None,self.clock.now())
        return self.trial.req[0]

class LoopDevice(GuardedStream,Fake):
    """墙钟线程演练。测量有相机解码负载时接收交接与分块处理的行为。"""
    def __init__(self,problem=None):
        super().__init__()
        self.diagnostics={}
        self.problem=problem
        self.trial=StreamTrial(self,SYN,Stamp(),time.sleep,lambda:None,lambda:None)
        self.sent=0
        self.last_request=0
    def read(self,h):
        if self.pending:
            due,data=self.pending[0]
            dt=(due-time.monotonic_ns())/1e9
            if dt<=.002:
                if dt>0:time.sleep(dt)
                return self.pending.pop(0)[1]
        time.sleep(.001)
        return b""
    def queues(self,h):
        error=2 if self.problem=="overrun" and self.sent and len(self.reader.raw)>=256 else 0
        return dict(errors=error,rx_pending=0,tx_pending=0)
    def send105(self,h):
        return GuardedStream.send105(self,h)
    def make_write(self,h):
        assert not self.pending and self.opens==1 and not self.closes
        start=time.monotonic_ns()
        self.tx.append(start)
        n=self.sent
        self.sent+=1
        payload=packet(311 if n%2==0 else 350,n)
        if self.problem=="alarm":payload=b"Servo ID:12 status: failed.\r\n"
        if self.problem=="cut":payload=payload[:256]
        if self.problem=="timeout":payload=b""
        if self.problem=="incomplete":payload=payload.replace(b'"tT":48,',b'')
        if self.problem=="torque":payload=payload.replace(b'"torswitchG":1',b'"torswitchG":0')
        if self.problem=="reset":payload=b"rst:0x1\n"
        if self.problem=="volts":payload=payload.replace(b'"v":1210',b'"v":400')
        if self.problem=="error_17" and n==17:payload=b"overcurrent\n"
        offset=0
        for part in parts(payload,None if n%2==0 else n):
            offset+=len(part)
            self.pending.append((start+22*MS+round(offset*10**10/115200),part))
        return len(WIRE)

def matrix():
    out=[]
    for freq in (5,10,20):
        for n in SIZES:
            for grouping in ("64B","random"):
                # 受控分片的主机解析能力与 115200 物理链路带宽分开计算。
                first=90_000_000_000
                spans=[]
                for index in range(12):
                    data=packet(n,index)
                    d=Tape(data,None if grouping=="64B" else index)
                    d.clock.t=first+index*(10**9//freq)
                    r=d.consume()
                    assert r["valid"] and r["rx_length"]==n and d.trial.raw==data
                    assert len(d.tx)==1 and r["decoded"]["torque"]==[1]*6
                    spans.append(r["tx_ns"])
                assert hz(spans)==freq
                out.append(dict(mode=grouping,hz=freq,bytes=n,pass_count=len(spans),
                                min_8n1_ms=(n+len(WIRE))*10000/115200,
                                accommodates_wire_only=(n+len(WIRE))*10*freq<=115200))
    for data in (packet(311)[:256],packet(311).replace(b'"v":1210',b'"v":'),packet(311)[:-1],
                 packet(311).replace(b'"tT":48,',b''),packet(311).replace(b'"v":1210',b'"v":121'),
                 b'',b'boot:0x1\n',b'overcurrent\n',msg(torswitchS=0),msg(r=float("nan")),packet(311)*2):
        d=Tape(data)
        try:d.consume()
        except RuntimeError:pass
        else:raise AssertionError("invalid input accepted")
        assert len(d.tx)==1 and not d.trial.observed
    d=Tape(packet(311),overrun=True)
    try:d.consume()
    except RuntimeError as ex:assert str(ex)=="COM_ERROR"
    else:raise AssertionError("overrun ignored")
    assert len(d.reader.raw)==256 and not d.trial.observed
    # 证明上一版同样能容纳 1024 B，排除应用 256 B 上限假说。
    orig=Fake(answer=lambda i:packet(1024))
    prior=orig.trial.run()
    assert prior["accepted"]==101 and prior["closed"]
    return dict(kind=SYN,dimensions=out,negative_cases=12,old_1024B=prior["accepted"],serial_opens=0)

def failures():
    results=[]
    # 缩短的只是合成串口启动等待，实机保持原 1.5 s。
    with patch.object(joint,"QUIET_NS",10*MS),patch.object(Fake,"send105",LoopDevice.make_write):
        for reason in ("overrun","timeout","cut","incomplete","torque","reset","volts","alarm","error_17"):
            d=LoopDevice(reason)
            r=d.trial.run()
            assert d.sent==(18 if reason=="error_17" else 1) and d.opens==d.closes==1 and r["closed"],(reason,r["reason"],d.sent)
            assert r["reason"] and not r["rx07_complete"] and not d.reader.thread.is_alive()
            if reason=="overrun":
                assert r["reason"]=="COM_ERROR" and r["raw_size"]==256 and len(r["serial_errors"])==1
            results.append((reason,r["reason"],r["completed_writes"],r["accepted"]))
    return results
if __name__=="__main__":
    result=matrix()
    result.update(threaded_faults=failures())
    print('matrix',len(result['dimensions']),sum(x['pass_count'] for x in result['dimensions']),'old',result['old_1024B'])
    print(result["threaded_faults"])
    put(CHECK/"matrix.json",result)
