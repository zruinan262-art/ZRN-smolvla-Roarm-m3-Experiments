"""虚拟时钟和串口替身。测试不会实例化任何 Windows API、相机或真实串口。"""
import unittest
import json
import ast
from joint import *
from pair import slots
from evidence import describe

TEST=dict(T=1051,x=344.9,y=4,z=206,tit=.056,b=.0138,s=0,e=1.61,t=.01,r=-.006,g=3.13,
          tB=-44,tS=0,tE=128,tT=48,tR=32,tG=-20,v=1210,**{k:1 for k in TORQUE})
def msg(**fields):
    return (json.dumps(dict(TEST,**fields),separators=(",",":"))+"\r\n").encode()

class Fake:
    def __init__(self,answer=lambda i:msg(),lag=35,boot=b"",bad=None):
        self.ns=900000000
        self.tx=[]
        self.pending=[]
        self.opens=self.closes=0
        self.answer=answer
        self.lag=lag
        self.boot=boot
        self.bad=bad
        self.trial=Trial(self,SYN,Stamp(self.now,self.now),self.wait,lambda:None,lambda:None)
    def now(self): return self.ns
    def wait(self,t): self.ns+=max(1,round(t*1e9))
    def inventory(self):
        return dict(com="COM4",instance_match=self.bad!="identity",vid_pid="10C4:EA60",status="OK")
    def open_fixed(self):
        self.opens+=1
        if self.bad=="busy": raise OSError()
        return 7
    def state(self,h):
        return dict(baud=115200,bits=8,parity=0,stop_code=0,flags=1,software_flow=False,dtr_mode=0,rts_mode=0)
    def query_driver(self,h,k):
        if k==rx.GET_LINES:
            return dict(available=True,dtr=False,rts=False,mask=int(self.bad=="lines" and bool(self.tx)))
        return dict(available=False)
    def configure_io(self,h): return [0xffffffff,0,0,0,70]
    def queues(self,h):
        return dict(errors=2 if self.bad=="driver" and self.tx else 0,rx_pending=0,tx_pending=0)
    def send105(self,h):
        assert not self.pending and self.opens==1 and not self.closes
        i=len(self.tx)
        self.tx.append(self.ns)
        if self.bad=="partial":return 5
        payload=self.answer(i)
        if payload:
            self.pending=[(self.ns+self.lag*MS,payload[:18]),(self.ns+(self.lag+1)*MS,payload[18:])]
            self.pending=[a for a in self.pending if a[1]]
        return len(WIRE)
    def read(self,h):
        if self.boot:
            x,self.boot=self.boot,b""
            return x
        if self.pending and self.pending[0][0]<=self.ns:return self.pending.pop(0)[1]
        return b""
    def close(self,h):self.closes+=1

def simulate(**kw):
    d=Fake(**kw)
    log=d.trial.run()
    assert len(d.tx)<=101 and d.opens<=1 and d.closes==int(log["opened"])
    assert all(y-x>=95*MS for x,y in zip(d.tx,d.tx[1:]))
    return d,log

class Check(unittest.TestCase):
    def test_success(self):
        d,l=simulate()
        self.assertIsNone(l["reason"])
        self.assertTrue(l["rx07_complete"] and l["rx06_pass"])
        self.assertEqual(len(d.tx),101)
        self.assertEqual(l["stop_ns"]-l["start_ns"],10**10)
        self.assertEqual(bytes(d.trial.tx),b'{"T":105}\n'*101)
        with self.assertRaises(RuntimeError): d.trial.run()
    def test_alarms(self):
        for line in [b"Servo ID:12 status: failed.\r\n",b"rst:0x1",b"overcurrent",b"Temperature is too high",b"Low operating voltage detected",b"abc",msg()]:
            self.assertEqual(len(simulate(boot=line)[0].tx),0)
        for bad in ["driver","lines","partial"]:
            self.assertEqual(len(simulate(bad=bad)[0].tx),1)
        for bad in ["busy","identity"]:
            self.assertEqual(len(simulate(bad=bad)[0].tx),0)
    def test_stops(self):
        for fault in [b"",b"{}",msg(v=0),msg(v=1261),msg(torswitchG=0),msg(r=math.pi,g=0),
                    msg(tR=5000),msg(tE=float('nan')),msg(tG=None),msg(stall=True),msg()*2,
                    msg().replace(b'"v":1210',b'"v":970,"v":1200'),b"Guru Meditation\n"]:
            d,l=simulate(answer=lambda i:fault)
            self.assertEqual(len(d.tx),1)
            self.assertFalse(l["rx06_pass"])
            self.assertTrue(l["reason"])
    def test_mid_run(self):
        for bad in [msg(x=600),msg(b=.5),msg(torswitchS=0),b"",b"overcurrent\n",b"boot:0x22"]:
            d,l=simulate(answer=lambda i:bad if i==17 else msg())
            self.assertTrue(l["rx06_pass"] and not l["rx07_complete"])
            self.assertEqual(len(d.tx),18)
    def test_late_skip(self):
        d,l=simulate(lag=130)
        self.assertEqual(len(d.tx),51)
        self.assertEqual(len(l["skipped"]),50)
    def test_no_fill(self):
        d,l=simulate()
        frames=[dict(seq=i,camera_ns=l["start_ns"]+i*PERIOD+(33 if i==1 else 50)*MS) for i in range(99)]
        table=slots(l,frames)
        s=describe(l,frames,table)
        self.assertEqual(s["pairs"],{"10":0,"25":98,"50":98})
        self.assertIsNone(table[1]["state"])
        self.assertIsNone(table[99]["image"])
        self.assertAlmostEqual(s["rx_hz"],10)
        self.assertFalse(s["training_eligible"])
    def test_wire(self):
        tree=ast.parse((HERE/"native.py").read_bytes())
        calls=[x.func.attr for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)]
        self.assertEqual(calls.count("create"),1)
        self.assertEqual(calls.count("_send"),1)
        self.assertFalse({"SetCommState","EscapeCommFunction","PurgeComm"}&set(calls))
if __name__=="__main__":unittest.main()
