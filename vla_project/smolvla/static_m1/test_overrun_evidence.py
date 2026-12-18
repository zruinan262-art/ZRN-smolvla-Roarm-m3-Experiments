"""复现 RX03 的队列顺序。所有字节都是合成输入，不尝试还原真实 29 字节。"""
import json
import unittest
from unittest.mock import Mock
from test_rx import Fake
from overrun_evidence import OverrunEvidence


def state(n=29, err=2, tx=0):
    return dict(errors=err, rx_pending=n, tx_pending=tx)


class Tests(unittest.TestCase):
    def test_order(self):
        # 对照同一错误。15 次空读后才报告 29 字节。两种流程都必须停止、只关闭一次。
        for capture in (False,True):
            dev = Fake()
            dev.read = Mock(return_value=b"")
            dev.queues = lambda h: state() if dev.read.call_count==15 else state(0,0)
            data = b"rst:0x1 (POWERON_RESET)\r\n".ljust(29)
            cb = Mock(return_value=data)
            snap = OverrunEvidence(dev.queues,cb)
            snap.nonblocking_verified = capture
            dev.queues = snap.queues
            row = dev.observe()
            self.assertEqual(dev.read.call_count,15)
            self.assertEqual(row["serial_alerts"][0]["decoded"],["OVERRUN"])
            self.assertEqual(row["serial_alerts"][0]["rx_pending"],29)
            self.assertEqual(row["rx"]["n_bytes"],0)
            self.assertFalse(row["full_window"])
            self.assertTrue(row["closed"])
            self.assertEqual(dev.calls.count("close"),1)
            self.assertEqual(dev.calls.count("open"),1)
            if capture:
                cb.assert_called_once_with(55,29)
                self.assertTrue(snap.record["startup_hint"])
                self.assertFalse(snap.record["usable"])
            else:
                cb.assert_not_called()

    def test_other_faults(self):
        for event in [state(0),state(tx=1),state(err=10),state(err=0),state(err=8)]:
            cb = Mock()
            snap = OverrunEvidence(lambda h:event,cb)
            snap.nonblocking_verified = True
            self.assertIs(snap.queues(1),event)
            cb.assert_not_called()

    def test_bounded_and_no_raw(self):
        for raw in [b"", b"PRIVATE_EXAMPLE", b"Servo ID:16 status: failed.", b"x"*4097, OSError()]:
            cb = Mock(side_effect=[raw])
            snap = OverrunEvidence(lambda h:state(9000),cb)
            snap.nonblocking_verified = True
            for _ in range(2):
                self.assertEqual(snap.queues(55),state(9000))
            cb.assert_called_once_with(55,4096)
            self.assertNotIn("PRIVATE_EXAMPLE", json.dumps(snap.record))
            self.assertFalse(snap.record["training_eligible"])
            self.assertEqual(snap.record["verified_joint_samples"],0)
            if raw == b"Servo ID:16 status: failed.":
                self.assertTrue(snap.record["servo_failure_hint"])
            if isinstance(raw,OSError) or len(raw)>4096:
                self.assertIn("read_failure",snap.record)


if __name__=="__main__":
    unittest.main()
