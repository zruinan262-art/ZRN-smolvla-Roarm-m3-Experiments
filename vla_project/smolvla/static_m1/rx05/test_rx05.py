"""仅回放已保存的字节与时刻，真实后端从未构造。临时输入输出限定在 F 盘。"""
import unittest
from unittest.mock import patch
import tempfile
import json
from pathlib import Path
import ast
from timeline import (ID,SITE,RX04,HERE,PERIOD,COUNT,Frames,timestamped_grid,SYN,REAL,CLOCK,
                      read,check_config,put,need,sha)
from offline import (START,EPOCH,Fake,Tape,blocks,mock_run,geometry,RAW)
import powered
from archive import deliver, readback

def simulate(dev,ready=lambda:None):
    with tempfile.TemporaryDirectory(dir=SITE/"tmp") as dst:
        return mock_run(Path(dst),dev,ready)


class Tests(unittest.TestCase):
    def test_unarmed(self):
        self.assertFalse(powered.PERMIT.exists() or powered.SESSION.exists())
        with patch.object(powered.last,"Native",side_effect=AssertionError("PHYSICAL")) as forbidden:
            with self.assertRaisesRegex(ValueError,"NO_ONSITE_AUTHORIZATION"):
                powered.main()
            forbidden.assert_not_called()
        with self.assertRaises(ValueError):
            powered.scope(read(RX04/"checks/onsite.json"))
        self.assertEqual(check_config()["target_hz"],10)

    def test_no_actions(self):
        for f in HERE.glob("*.py"):
            if f.name.startswith("test"):continue
            root=ast.parse(f.read_text())
            attrs={n.attr for n in ast.walk(root) if isinstance(n,ast.Attribute)}
            self.assertFalse(attrs & {"WriteFile","send","sendall","setDTR","setRTS","Serial",
                                     "SetCommState","EscapeCommFunction","send_command","PurgeComm"})
        self.assertEqual(len(powered.current_sources()),24)

    def test_exact_inputs(self):
        self.assertEqual(sha(RX04/"checks/servo-alert.txt"),read(RX04/"observations/open.json")["rx"]["sha256"])
        packet=(RX04/"checks/servo-alert.txt").read_bytes()
        for value in (packet,b"Servo ID:16 status: failed.\r\n",b"Servo ID:17 status: failed.\r\n"):
            link,(r,raw,extra)=simulate(Tape([(START+38000000,value)]))
            self.assertEqual(raw,value)
            self.assertEqual(link.fault,"SERVO_COMM_FAILURE")
            self.assertEqual(link.stop-START,38000000)
            self.assertTrue(r["closed"] and not r["full_window"])
            self.assertFalse(link.states)

    def test_silent(self):
        link,(rec,_,_)=simulate(Tape([]))
        self.assertEqual(link.start,START)
        self.assertEqual(link.stop-START,10_000_000_000)
        self.assertTrue(rec["full_window"] and rec["closed"])
        self.assertEqual(rec["serial_attempts"],1)
        self.assertEqual(rec["successful_closes"],1)
        self.assertFalse(rec["application_tx_bytes"] or rec["reconnect_allowed"])
        self.assertFalse(link.states)
        self.assertIsNone(link.point(START+8))

    def test_confirmed_stop(self):
        with tempfile.TemporaryDirectory(dir=SITE/"tmp") as tmp:
            link,(record,_,_)=mock_run(Path(tmp),Tape([(START+60_000_000,b"rst:0x3")]))
            self.assertEqual(link.fault,"BOOT_SIGNATURE")
            self.assertEqual(record["successful_closes"],1)
            dev=Tape([])
            _,(second,_,_)=mock_run(Path(tmp),dev)
            self.assertFalse(second["opened"])
            self.assertNotIn("open",dev.calls)

    def test_alerts(self):
        for b in [b"rst:0xb",b"ESP-ROM:","Initialize LittleFS".encode(),
                  b"low operating voltage",b"Servo overcurrent",b"temperature is too high",
                  b'{"T":1051,"b":1}\n',b'{"T":1051,"T":1051}\n']:
            pairs=[(START+100_000,b[:3]),(START+200_000,b[3:])]
            link,(row,_,_)=simulate(Tape(pairs))
            self.assertTrue(row["faults"],b)
            self.assertTrue(row["closed"])
            self.assertIsNotNone(link.fault)
            self.assertFalse(link.states)

    def test_disallowed(self):
        count=[0]
        def denied():
            count[0]+=1
            raise RuntimeError("DECLINED")
        dev=Tape([])
        link,(r,_,_)=simulate(dev,denied)
        self.assertFalse("open" in dev.calls or link.attempts)
        self.assertEqual(r["faults"],["DECLINED"])

    def test_io_faults(self):
        for dev in [Fake(error="busy"),Fake(error="framing"),Fake(error="changed"),Fake(error="cancel"),
                    Fake(2,part=b"BUFFER"),Fake(2,tx=1),Fake(2,mode=(0,0,0,0,0))]:
            link,(r,_,frag)=simulate(dev)
            self.assertTrue(r["faults"])
            self.assertEqual(link.attempts,1)
            self.assertEqual(link.closes,int(r["opened"]))
            if frag:
                self.assertTrue(r["fragment"] and not r["fragment"]["usable"])

    def test_gaps(self):
        link,(r,_,_)=simulate(Tape(blocks()))
        states=link.states
        self.assertEqual(len(states),100)
        self.assertFalse(any(s["fresh"] or s["action"] for s in states))
        self.assertEqual([s["rx_ns"] for s in states],[t for t,d in blocks() if d.endswith(b"\n")])
        def grid(s,t):
            frames=[dict(kind=SYN,clock="MOCK_NS",seq=i,mono_ns=ts,before_ns=ts-10,utc_ns=EPOCH+ts)
                    for i,ts in enumerate(t)]
            return timestamped_grid(SYN,"MOCK_NS",START,link.stop,frames,s,ended=True)
        t=states[0]["rx_ns"]
        self.assertEqual(grid(states,[t-1])["arrival_pairs"],0)
        self.assertEqual(grid(states,[t+50_000_000])["arrival_pairs"],1)
        self.assertEqual(grid(states,[t+50_000_001])["arrival_pairs"],0)
        self.assertEqual(grid([dict(states[0],coalesced=True)],[t+1])["arrival_pairs"],0)
        shifted=dict(states[0],rx_ns=START+90_000_000)
        pair=grid([shifted],[START+95_000_000,START+106_000_000])
        self.assertEqual(pair["outcome_counts"]["ALREADY_USED"],1)
        self.assertFalse(pair["verified_pairs"] or pair["training_eligible"])
        for field,value in [("kind",REAL),("clock",CLOCK),("action",[0]*6)]:
            with self.assertRaises(ValueError):
                grid([dict(states[0],**{field:value})],[t+1])

    def test_static_jump(self):
        base=json.loads((RAW/"response.bin").read_bytes().splitlines()[0])
        for change in ({"v":1270},{"v":630},{"b":base["b"]+.21},{"r":3.141592653,"g":0}):
            msgs=[(START+i*PERIOD,json.dumps(d).encode()+b"\n")
                  for i,d in enumerate([base,dict(base,**change)])]
            link,(record,_,_)=simulate(Tape(msgs))
            self.assertTrue(record["faults"])
            self.assertEqual(len(link.states),1)
            self.assertIsNone(link.point(START+PERIOD))
            self.assertTrue(record["closed"])

    def test_early_archive_and_corruption(self):
        with tempfile.TemporaryDirectory(dir=SITE/"tmp") as dst:
            path=Path(dst)
            (path/"frames").mkdir()
            link,(r,_,_)=mock_run(path,Tape([(START+1_000_000,b"rst:0x3")]))
            g=Frames(SYN,"MOCK_NS",START,None)
            deliver(path,r,g,link.states,geometry())
            s=readback(path)
            self.assertEqual(s["saved_frames"],0)
            self.assertEqual(s["outcome_counts"],{"STOPPED":100})
            self.assertFalse(s["full_window"])
            with (path/"feedback.json").open("ab") as f:f.write(b" ")
            with self.assertRaisesRegex(ValueError,"ARTIFACT_HASH"):
                readback(path)


if __name__=="__main__":
    unittest.main(verbosity=2)
