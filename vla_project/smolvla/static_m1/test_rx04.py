"""RX04 台架替身。文件均位于临时目录，无 Windows 或真实端口调用。"""
import ctypes as c
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from test_rx03 import Stub
import rx04_once as r


class Fake(Stub):
    def __init__(self, err=0, tx=0, mode=r.IMMEDIATE, packet=b"", part=b"", error=None):
        super().__init__(packet,error=error)
        self.d["baud"]=115200
        self.err,self.tx,self.mode,self.part=err,tx,mode,part
        self.seen=0
        self.special=[]

    def read_mode(self,h):
        return self.mode

    def limited(self,h,n):
        self.special.append((h,n))
        if isinstance(self.part,Exception):
            raise self.part
        return self.part[:n]

    def read(self,h):
        self.seen+=1
        return super().read(h)

    def queues(self,h):
        if self.seen==15 and (self.err or self.tx):
            return dict(errors=self.err,tx_pending=self.tx,rx_pending=29)
        return super().queues(h)


class TestRX04(unittest.TestCase):
    def run_at(self,dev,d):
        row,data,extra = r.acquire(dev,Path(d),now=lambda:dev.time,pause=dev.wait)
        self.assertEqual(row["arm_commands"],0)
        self.assertEqual(row["application_tx_bytes"],0)
        self.assertFalse(row["training_eligible"] or row["reconnect_allowed"])
        self.assertLessEqual(dev.calls.count("open"),1)
        self.assertEqual(row["successful_closes"],int(row["opened"]))
        return row,data,extra

    def test_one_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=self.run_at(Fake(),tmp)[0]
            self.assertTrue(a["full_window"] and a["closed"])
            self.assertEqual(a["receive_end_ms"]-a["receive_start_ms"],10000)
            self.assertEqual(json.loads((Path(tmp)/"attempt.json").read_bytes())["id"],r.ID)
            self.assertEqual(self.run_at(Fake(),tmp)[0]["open_attempts"],0)

    def test_overrun(self):
        b=b"rst:0x1 (POWERON_RESET)\r\n".ljust(29)
        dev=Fake(2,part=b+b"NO_OTHER_BYTES")
        with tempfile.TemporaryDirectory() as tmp:
            row,data,frag=self.run_at(dev,tmp)
            self.assertEqual(dev.special,[(55,29)])
            self.assertEqual((data,frag),(b"",b))
            self.assertTrue(row["fragment"]["startup_hint"])
            self.assertFalse(row["full_window"] or row["fragment"]["usable"])
            self.assertEqual(row["serial_alerts"][0]["errors"],2)
            self.assertEqual(row["feedback"]["messages"],0)
            self.assertTrue(row["closed"] and row["faults"])

    def test_other_errors(self):
        for dev in (Fake(2,tx=1),Fake(10),Fake(2,mode=(0,0,0,0,0)),Fake(error="busy"),
                    Fake(error="identity"),Fake(error="cancel"),Fake(error="changed"),
                    Fake(packet=b"Servo ID:16 status: failed.\r\n"),Fake(packet=b"ESP-ROM:")):
            with tempfile.TemporaryDirectory() as tmp:
                row,_,_=self.run_at(dev,tmp)
                self.assertTrue(row["faults"])
                self.assertFalse(dev.special)

    def test_fragment_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            row,_,_=self.run_at(Fake(2,part=OSError()),tmp)
            self.assertEqual(row["fragment"]["read_failure"],"OSError")
            self.assertTrue(row["closed"] and row["faults"])

    def test_native_bound(self):
        dev=object.__new__(r.Native)
        dev.buf=c.create_string_buffer(4096)
        dev.receive=Mock(return_value=True)
        self.assertEqual(dev.limited(55,29),b"")
        self.assertEqual(dev.receive.call_args.args[2],29)
        for n in (0,4097,-1):
            with self.assertRaises(RuntimeError):
                dev.limited(55,n)
        self.assertEqual(dev.receive.call_count,1)

    def test_no_plaintext(self):
        with tempfile.TemporaryDirectory() as tmp:
            row,data,frag=self.run_at(Fake(2,packet=b"UNRELATED\n",part=b"PRIVATE_EXAMPLE"),tmp)
            self.assertNotIn("PRIVATE_EXAMPLE",json.dumps(row))
            self.assertNotIn("UNRELATED",json.dumps(row))
            self.assertEqual(data,b"UNRELATED\n")
            self.assertEqual(frag,b"PRIVATE_EXAMPLE")
            with patch.object(r,"dpapi",side_effect=[b"sealed",frag]):
                doc=r.save_payload(Path(tmp),"quarantine",frag)
            self.assertTrue(doc["roundtrip_verified"])
            self.assertEqual((Path(tmp)/doc["file"]).read_bytes(),b"sealed")


if __name__=="__main__":
    unittest.main()
