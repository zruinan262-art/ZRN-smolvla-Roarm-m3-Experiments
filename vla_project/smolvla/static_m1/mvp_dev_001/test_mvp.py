"""只验收新增的固定窗口、唯一性与通信故障边界。"""
import unittest
from mvp import measure,PERIOD,MS

class Boundary(unittest.TestCase):
    def test_window(self):
        times=[i*PERIOD for i in range(25)]
        rows=[dict(index=i,tx_ns=t,rx_ns=t,valid=True) for i,t in enumerate(times)]
        frames=[dict(seq=i,camera_ns=t+100*MS) for i,t in enumerate(times)]
        def check(r=rows,f=frames):
            return measure(0,r,f)
        with self.assertRaises(ValueError):check(f=frames+[frames[-1]])
        with self.assertRaises(ValueError):check(r=rows+[rows[-1]])
        with self.assertRaises(ValueError):check(r=[dict(rows[0],valid=False)]+rows[1:])
        self.assertEqual(check(f=frames[3:])["matched"],22)
        self.assertEqual(check(f=frames[2:])["matched"],23)
        self.assertEqual(check(f=[dict(frames[0],camera_ns=100*MS+1)]+frames[1:])["matched"],24)
        self.assertEqual(check()["matched"],25)
        self.assertEqual(check(r=rows[1:])["empty"],[0])
