"""002 补充验收。验证回合恢复、重采标签泄漏防护和源版本限定。"""
from m2 import *
from station import Station
from shadow_dataset import label, inspect_shadow
from shadow import SP, SD
from mock_axes import candidate
from drag import UNLABELED
from session_store import LIVE
from copy import deepcopy
import unittest
import sys


class Recollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row={k:records(SP/(k+".jsonl"))[179] for k in
                   ("mock_writes","mock_receipts","approved","computed","reference","states")}

    def decode(self,x):
        return label(x["mock_writes"],x["mock_receipts"],x["approved"],179,
                     candidate(x["reference"]["intended_ticks"]),x["computed"]["decided_ns"])

    def test_read_from_counts_not_measurement(self):
        x=deepcopy(self.row)
        y=self.decode(x).tolist()
        self.assertNotEqual(y,x["states"]["state_rad"])
        x["states"]["state_rad"]=[-11]*6
        self.assertEqual(y,self.decode(x).tolist())

    def test_mutation_after_review(self):
        for k,value in [("mock_target_rad",[0]*6),("sent_counts",[1000]*7),("transport","SERIAL"),
                     ("real_tx",True),("seq",180),("mock_write_ns",999*NS)]:
            x=deepcopy(self.row)
            x["mock_writes"][k]=value
            with self.assertRaises(ValueError):
                self.decode(x)

    def test_wrong_role_local_goal_and_unknown_ack(self):
        for where,key,v in [("mock_receipts","mock_ack","UNKNOWN"),("mock_receipts","real_ack",True),
                ("approved","real_motion_approved",True),("approved","moveit","PENDING"),("approved","clipped",True),
                ("reference","intended_ticks",[0,0,1101,0,0,221])]:
            x=deepcopy(self.row);x[where][key]=v
            with self.assertRaises(ValueError):
                self.decode(x)

    def test_source_scope(self):
        for folder in [LIVE/read(OUT/"drag.json")["episode"],EP,P/"raw/CAPTURE",M,OLD]:
            with self.assertRaisesRegex(ValueError,"NO_PHONE_OR_REAL_SOURCE"):
                inspect_shadow(folder)
        self.assertFalse((SP/"intent.jsonl").exists())
        self.assertFalse((SD/"READY.json").exists())
        self.assertTrue(all((SP/(k+".jsonl")).stat().st_size==0 for k in ["real_ack","real_feedback","real_writes"]))

    def test_reopen_failed_from_f_drive(self):
        ep=read(OUT/"ui-test.json")["episodes"][0]
        s=Station()
        try:
            for invalid in ("../exit","drag-XXX",ep["episode"]+"/x"):
                with self.assertRaises(ValueError):
                    s.reopen(invalid)
            s.reopen(ep["episode"])
            view=s.snapshot()
            self.assertEqual(view["state"],"SAVED")
            self.assertEqual(view["recorded"],ep["frames"])
            self.assertEqual(view["result"]["issues"],ep["issues"])
            self.assertEqual(view["action_label"],UNLABELED)
            self.assertTrue(view["failed"])
            self.assertEqual([ev["code"] for ev in view["events"]],["HIDDEN","GRIP_MARK","VISIBLE","RELEASE_MARK","FAIL"])
            with self.assertRaises(ValueError):
                s.picture(ep["episode"],ep["frames"])
            self.assertTrue(s.picture(ep["episode"],ep["frames"]-1).startswith(b"\xff\xd8"))
        finally:
            s.close()


if __name__=="__main__":
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Recollection)
    names=[case._testMethodName for case in suite]
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    fresh(OUT/"followup.json",dict(**FLAGS,id=ID+"/DRAG-I",passed=True,n=result.testsRun,cases=names))
