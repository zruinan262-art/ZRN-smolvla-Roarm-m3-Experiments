"""只用内存替身与临时文件验证 RX03。没有设备探测或真实串口。"""
import json
import tempfile
import unittest
from pathlib import Path
from test_rx import Fake
from rx03_once import observe


class Stub(Fake):
    def inventory(self):
        row = super().inventory()
        return dict(row, vid_pid="10C4:EA60", status="OK", instance_match=True,
                    audit=dict(checks=dict.fromkeys("123456789", True)))


def trial(folder, *pieces, error=None):
    d = Stub(*pieces, error=error)
    data = observe(d, Path(folder), now=lambda: d.time, pause=d.wait)
    assert d.calls.count("open") == data["open_attempts"] <= 1
    assert d.calls.count("close") == int(data["opened"])
    assert "RX_DIGEST" not in data["faults"]
    assert data["application_tx_bytes"] == 0 and not data["reconnect_allowed"]
    return data


class TestOnce(unittest.TestCase):
    def test_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            row = trial(tmp)
            self.assertTrue(row["closed"] and row["full_window"])
            self.assertEqual(row["receive_end_ms"] - row["receive_start_ms"], 10000)
            self.assertEqual(trial(tmp)["open_attempts"], 0)

    def test_fault(self):
        for reason in ("identity","busy","framing","disconnect","configure","cancel","tx","changed"):
            with tempfile.TemporaryDirectory() as tmp:
                row = trial(tmp,error=reason)
                self.assertTrue(row["faults"])
                self.assertEqual(row["open_attempts"],int(reason!="identity"))

    def test_markers(self):
        for b in (b"rst:0x1 (POWERON_RESET)",b"Servo ID:16 status: failed.\r\n",
                  b"low operating voltage",b"Servo overcurrent detected.", b"temperature is too high"):
            with tempfile.TemporaryDirectory() as tmp:
                row = trial(tmp,b[:3],b[3:],b"more\n")
                self.assertTrue(row["faults"] and row["closed"])
                self.assertTrue(row["alerts"])
                self.assertEqual(row["rx"]["n_bytes"], len(b))

    def test_feedback(self):
        v = dict(T=1051,x=20,y=0,z=10,tit=0,b=.1,s=1,e=-1,t=.25,r=.01,g=.2,v=1200,
                 extra="PRIVATE_EXAMPLE")
        b = json.dumps(v).encode()+b"\r\n"
        with tempfile.TemporaryDirectory() as tmp:
            row = trial(tmp,b[:20],b[20:])
            self.assertEqual(row["feedback"]["messages"],1)
            self.assertEqual(row["reported_t1051"][0]["fields"]["r"],.01)
            self.assertEqual(row["rows"][0]["volts"],12.)
            self.assertNotIn("PRIVATE_EXAMPLE",json.dumps(row))
            self.assertFalse(row["training_eligible"])


if __name__ == "__main__":
    unittest.main()
