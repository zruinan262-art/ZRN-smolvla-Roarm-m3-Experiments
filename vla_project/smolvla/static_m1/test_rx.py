"""仅内存替身，不触及设备或 Windows API。"""
import ast
import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import Mock
import windows_rx as w


class Fake:
    # 10 秒由单调虚拟时钟推进，不需要等待真实硬件。
    def __init__(self, *chunks, error=None):
        self.time = 0
        self.calls = []
        self.chunks = list(chunks)
        self.error = error
        self.d = w.DCB(flags=0x1091, bits=8, baud=9600).view()
        self.lines = dict(available=True, mask=3, dtr=True, rts=True)
        self.stats = dict(available=True, **dict.fromkeys(w.STATS, 0))

    def inventory(self):
        self.calls.append("inventory")
        if self.error == "identity":
            raise RuntimeError("IDENTITY_MISMATCH")
        return {"com": "COM4"}

    def open_rx(self):
        self.calls.append("open")
        if self.error == "busy":
            raise OSError()
        return 55

    def state(self, h):
        return self.d.copy()

    def configure(self, h, d):
        if self.error == "configure":
            raise OSError()
        self.d["baud"] = 115200

    def query_driver(self, h, op):
        if self.error == "unsupported":
            return {"available": False, "winerror": 1}
        if op == w.GET_LINES:
            return self.lines.copy()
        return self.stats.copy()

    def queues(self, h):
        return dict(errors=8 if self.error == "framing" else 0, rx_pending=0,
                    tx_pending=1 if self.error == "tx" else 0)

    def read(self, h):
        if self.error == "disconnect":
            raise OSError()
        if self.error == "cancel":
            raise KeyboardInterrupt()
        if self.error == "driver_tx":
            self.stats["tx"] = 1
        if self.error == "changed":
            self.lines["dtr"] = False
        return self.chunks.pop(0) if self.chunks else b""

    def close(self, h):
        self.calls.append("close")
        if self.error == "close":
            raise OSError()

    def wait(self, s):
        self.time += int(s * 1e9)

    def observe(self, step=1):
        return w.listen(self, step, lambda: self.time, self.wait)


class TestRX(unittest.TestCase):
    def test_only_read(self):
        src = Path(w.__file__).read_text(encoding="utf8")
        calls = {n.args[0].value for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == "entry"}
        self.assertEqual(calls, {"QueryDosDeviceW", "CreateFileW", "ReadFile", "GetCommState",
            "ClearCommError", "SetCommTimeouts", "DeviceIoControl", "CloseHandle"})
        api = object.__new__(w.Win)
        api.create = Mock(return_value=99)
        self.assertEqual(api.open_rx(), 99)
        api.create.assert_called_once_with(r"\\.\COM4", 0x80000000, 0, None, 3, 0, None)
        self.assertEqual((w.GET_LINES, w.GET_STATS, w.BAUD_ONLY),
                         tuple((27 << 16) | (x << 2) for x in (30, 35, 1)))
        self.assertEqual(w.c.sizeof(w.DCB), 28)
        api.io, api.timeouts = Mock(return_value=True), Mock(return_value=True)
        api.configure(99, {"baud":115200})
        api.io.assert_not_called()
        api.configure(99, {"baud":9600})
        self.assertEqual(api.io.call_count, 1)
        self.assertEqual(api.io.call_args[0][1], w.BAUD_ONLY)
        self.assertEqual(api.io.call_args[0][2]._obj.value, 115200)

    def test_baseline(self):
        s = r"USB\VID_10C4&PID_EA60\TEST"
        a = dict(Name="CP210x (COM4)", Service="silabser", Status="OK",
                 PNPDeviceID=s, ConfigManagerErrorCode=0)
        path = r"\Device\Silabser0"
        self.assertTrue(w.target([a], s, path, [path], "COM4", {})["instance_match"])
        for rows in ([], [a, a], [dict(a, Name="(COM5)")], [dict(a, PNPDeviceID=s+"2")],
                     [dict(a, ConfigManagerErrorCode=1)], [dict(a, Service="other")]):
            with self.assertRaises(RuntimeError):
                w.target(rows, s, path, [path], "COM4", {})
        new = r"\Device\Silabser1"
        audit = {}
        self.assertTrue(w.target([a], s, new, [new], "COM4", audit)["instance_match"])
        self.assertFalse(audit["installed_name"])
        for mapping, live, port in ((new, [path], "COM4"), (new, [new, path], "COM4"),
                                    (new, [new], "COM7"), ("OTHER", ["OTHER"], "COM4")):
            audit = {}
            with self.assertRaises(RuntimeError):
                w.target([a], s, mapping, live, port, audit)
            self.assertFalse(all(audit["checks"].values()))
            self.assertNotIn("TEST", json.dumps(audit))
        f = Fake(error="identity")
        self.assertFalse(f.observe()["opened"])
        self.assertEqual(f.calls, ["inventory"])

    def test_silence(self):
        f = Fake()
        a = f.observe()
        self.assertTrue(a["closed"] and w.may_repeat(a))
        self.assertEqual(f.calls, ["inventory", "open", "close", "inventory"])
        self.assertEqual(a["receive_end_ms"], 10000)
        self.assertEqual(a["rx"]["n_bytes"], 0)
        self.assertIsNone(a["robot_hz"])
        self.assertIsNone(a["rx"]["hardware_loss"])
        self.assertEqual(a["rx"]["reset_cause"], "UNDETERMINED")
        self.assertFalse(w.may_repeat(f.observe(2)))

    def test_split_reset(self):
        for data in (b"rst:0x1 (POWERON_RESET),boot:0x13", b"ESP-ROM:esp32",
                     b"Initialize LittleFS", b"ets Jun  8 2016", b"RoArm-M3 started.",
                     b"waiting for download", b"brownout detector", b"boot:0x3"):
            for j in range(1, len(data)):
                f = Fake(data[:j], data[j:])
                d = f.observe()
                self.assertTrue(d["rx"]["boot_signature"], data)
                self.assertFalse(w.may_repeat(d))
                self.assertEqual(f.calls.count("close"), 1)

    def test_serial_faults(self):
        for err in ("busy", "configure", "framing", "tx", "disconnect", "cancel",
                    "driver_tx", "close", "changed"):
            f = Fake(error=err)
            doc = f.observe()
            self.assertTrue(doc["faults"], err)
            self.assertFalse(w.may_repeat(doc))
            self.assertEqual(f.calls.count("open"), 1)
            self.assertEqual(f.calls.count("close"), int(err != "busy"))

    def test_no_line_changes(self):
        for flags in (0x11, 0x1001, 0x2021, 0x301, 0x100, 0x2001):
            f = Fake()
            f.d = w.DCB(flags=flags, baud=9600, bits=8).view()
            self.assertFalse(w.may_repeat(f.observe()))
            self.assertEqual(f.d["baud"], 9600)
        f = Fake()
        f.lines["rts"] = False
        self.assertFalse(w.may_repeat(f.observe()))
        self.assertEqual(f.d["baud"], 9600)
        self.assertFalse(Fake(error="unsupported").observe()["port_states"][0]["lines"]["available"])

    def test_no_raw_text(self):
        msg = b'Servo ID:16 status: failed.\r\nSensitiveWiFiExample\n{"T":1051}\n'
        d = Fake(msg[:14], msg[14:]).observe()
        self.assertNotIn("SensitiveWiFiExample", json.dumps(d))
        self.assertEqual(d["rx"]["servo_fail"], {"16": 1})
        self.assertEqual(d["rx"]["counts"]["t1051_unverified"], 1)
        self.assertEqual(d["rx"]["sha256"], hashlib.sha256(msg).hexdigest())
        self.assertFalse(w.may_repeat(Fake(b"\xff\xef\n").observe()))
        self.assertFalse(w.may_repeat(Fake(b"Servo overcurrent detected.").observe()))

    def test_policy(self):
        cfg = json.loads(Path("phase1.json").read_text())
        base = json.loads(Path("../offline_prep/pilot.json").read_text())
        self.assertEqual(cfg["target_hz"], 10)
        self.assertEqual(cfg["deferred_hz"], [20])
        for k, f in (("grid_tolerance_ms","grid_tolerance_fraction"),
                     ("max_state_age_ms","max_age_fraction"), ("max_pair_skew_ms","max_pair_skew_fraction")):
            self.assertEqual(cfg[k], 1000 / cfg["target_hz"] * base[f])
        self.assertEqual(cfg["max_clock_uncertainty_ms"], base["max_clock_uncertainty_ms"])
        self.assertFalse(cfg["hardware_next_phase"] or cfg["training_eligible"])


if __name__ == "__main__":
    unittest.main()
