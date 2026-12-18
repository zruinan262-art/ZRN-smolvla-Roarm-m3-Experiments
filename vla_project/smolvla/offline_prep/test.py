"""001.2/3/4/5 只测试协议、故障封存、数据隔离与预算门。没有训练和实机入口。"""
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import errno
import uuid

import cv2
import numpy as np

from capture import Recorder, packet_data, recover, control_profile
from common import TASK, PROJECT, OUT, LOCK, read, write, sha, records, jpeg, inside
from compare import validate,metrics
from export import convert
from intake import align,check_meta,split_guard,inspect_episode,review
from protocol import CFG, SYN, REAL, STREAMS, SOURCES, TX, Clock, physical,decode_tx,processor,Reject,rgb
from train_gate import TEMPLATE,check_plan,real_dataset,recorded_step
from fixture import metadata

SOURCE=PROJECT/"raw"/SYN/"check20-v1/test-check20-v1-0"
RESULT=OUT/SYN/("tests-"+uuid.uuid4().hex[:8]+".json")


class Safety(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cv2.setNumThreads(1)
        cls.base=read(SOURCE/"session.json")
        cls.raw={k:records(SOURCE/(k+".jsonl")) for k in STREAMS}
        cls.clock={k:Clock.fit(cls.base["anchors"][k]) for k in SOURCES}
        with (SOURCE/"frames.mjpg").open("rb") as f:
            cls.buf=[jpeg(f,row) for row in cls.raw["frames"][:3]]
        cls.comp=read(next((OUT/SYN/"comparison").glob("*.json")))

    def setUp(self):
        self.m=deepcopy(self.base)
        self.data=deepcopy(self.raw)
        self.ck=deepcopy(self.comp)
        self.tx=self.data["targets"][5]

    def align(self):
        return align(self.m,self.data,self.clock,20)

    def rejected(self,reason,func=None):
        with self.assertRaisesRegex(Reject,"^"+reason+"$"):
            (func or self.align)()

    def test_good_clock_and_grid(self):
        self.assertEqual(check_meta(self.m,SOURCE),20)
        a=self.align()
        self.assertEqual(len(a["state"]),120)
        self.assertEqual(a["timeline"][64]["camera_age_ms"],16)
        self.assertEqual(a["timeline"][64]["state_age_ms"],12)
        self.assertEqual(a["timeline"][64]["action_delay_ms"],3)
        self.assertEqual(a["timeline"][-1]["ack"],"UNCONFIRMED")

    def test_drop_camera(self):
        self.data["frames"].pop(52)
        self.rejected("IMAGE_GAP_OR_ORDER")

    def test_drop_state(self):
        self.data["states"].pop(51)
        self.rejected("STATE_GAP_OR_ORDER")

    def test_drop_target(self):
        self.data["targets"].pop(48)
        self.rejected("TARGET_GAP_OR_ORDER")

    def test_order(self):
        self.data["states"][1]["received_monotonic_ns"]=self.data["states"][0]["received_monotonic_ns"]
        self.rejected("STATE_GAP_OR_ORDER")

    def test_duplicate_jpeg(self):
        self.data["frames"][30]["sha256"]=self.data["frames"][31]["sha256"]
        self.rejected("DUPLICATE_IMAGE_REVIEW")

    def test_camera_reconnect(self):
        self.data["frames"][31]["camera"]["stream_id"]="second-stream"
        self.rejected("RECONNECTED_CAMERA")

    def test_only_buttons(self):
        self.data["targets"]=[]
        self.rejected("ACTION_LABEL_UNAVAILABLE")

    def test_missing_release(self):
        self.m["markers"].pop("release")
        self.rejected("MISSING_PHASE")

    def test_unobservable_success(self):
        self.m["review"]["target_visible"]=False
        self.rejected("VISUAL_REVIEW",lambda:check_meta(self.m,SOURCE))

    def test_too_short(self):
        self.m["markers"]["approach"]=5
        self.rejected("PRE_POST")

    def test_clock_drift(self):
        a=self.m["anchors"]["phone"]
        a[-1][0]+=20_000_000
        self.rejected("CLOCK_DRIFT",lambda:Clock.fit(a))

    def test_clock_uncertainty(self):
        a=self.m["anchors"]["windows"]
        for x in a:
            x[1]-=10_000_000
            x[2]+=10_000_000
        self.rejected("CLOCK_UNCERTAIN",lambda:Clock.fit(a))

    def test_clock_domain(self):
        self.tx["sent_ns"]=1
        self.rejected("CLOCK_EXTRAPOLATION")

    def test_uncausal(self):
        self.data["frames"][0]["host_rx_ns"]+=10_000_000
        self.rejected("NO_CAUSAL_INPUT")

    def test_irregular_grid(self):
        self.tx["decision_ns"]+=9_000_000
        self.rejected("NONUNIFORM_GRID")

    def test_late_state_cannot_duplicate(self):
        self.data["states"][15]["received_monotonic_ns"]+=10_000_000
        self.rejected("REUSED_OBSERVATION")

    def test_only_1hz(self):
        self.data["states"]=self.data["states"][::20]
        for i,s in enumerate(self.data["states"]):
            s["seq"]=i
        self.rejected("REUSED_OBSERVATION")

    def test_stale_j6(self):
        self.data["states"][30]["fresh_axes"][-1]=False
        self.rejected("ALARM_OR_STALE_AXIS")

    def test_voltage(self):
        self.data["states"][68]["voltage_alarm"]=1
        self.rejected("ALARM_OR_STALE_AXIS")

    def test_nonfinite(self):
        self.data["states"][9]["positions_rad"][0]=float("nan")
        self.rejected("NONFINITE_OR_DIMENSION")

    def test_jump(self):
        self.data["states"][9]["positions_rad"][0]+=.24
        self.rejected("JOINT_JUMP")

    def test_domain(self):
        self.data["states"][9]["positions_rad"][1]=9
        self.rejected("OUT_OF_RANGE")

    def test_gripper_once(self):
        g=[0.,0.,0.,0.,0.,.8]
        self.assertAlmostEqual(float(physical(g,"sdk_open_rad")[-1]),.8,places=6)
        self.assertAlmostEqual(float(physical(g,"wire_rad")[-1]),math.pi-.8,places=6)

    def test_sent_invalid(self):
        self.tx["write_complete"]=False
        self.rejected("ACTION_LABEL_UNAVAILABLE")

    def test_wrong_ack(self):
        self.tx.update(ack="CONFIRMED",ack_seq=200,ack_ns=self.tx["sent_ns"]+12000)
        self.rejected("ACK_MISMATCH")

    def test_valid_ack(self):
        self.tx.update(ack="CONFIRMED",ack_seq=5,ack_ns=self.tx["sent_ns"]+40000)
        self.assertEqual("CONFIRMED",self.align()["timeline"][5]["ack"])

    def test_limits_do_not_clip(self):
        self.tx["sent_counts"][3]=300
        self.tx["bounded_counts"][3]=300
        self.rejected("POST_LIMIT_RANGE")

    def test_bounded_not_equal_sent(self):
        self.tx["bounded_counts"][0]+=1
        self.rejected("BOUNDED_TX_MISMATCH")

    def test_shoulder_pair(self):
        for k in ("bounded_counts","sent_counts"):
            self.tx[k][2]+=1
        self.rejected("SHOULDER_MISMATCH")

    def test_feedback_is_not_a_label(self):
        for s,tx in zip(self.data["states"],self.data["targets"]):
            pos=decode_tx(tx).tolist()
            pos[-1]=math.pi-pos[-1]
            s["positions_rad"]=pos
        self.rejected("STATE_AS_ACTION")

    def test_mix(self):
        self.tx["kind"]=REAL
        self.rejected("MIXED_PROVENANCE")

    def test_blank(self):
        self.rejected("BLACK_OR_BLANK",lambda:rgb(cv2.imencode(".jpg",np.zeros((1080,1920,3),np.uint8))[1]))

    def test_commit_tamper(self):
        root=PROJECT/"raw"/SYN/("fault-"+uuid.uuid4().hex[:8])/("tamper-"+uuid.uuid4().hex[:8])
        root.mkdir(parents=True)
        self.m["episode"]=root.name
        write(root/"session.json",self.m)
        write(root/"COMMITTED.json",read(SOURCE/"COMMITTED.json"))
        with (root/"session.json").open("a") as f:
            f.write(" ")
        self.rejected("FILE_INTEGRITY",lambda:inspect_episode(root))
        self.assertFalse(review(root)["passed"])

    def test_duplicate_conversion(self):
        self.rejected("DUPLICATE_CONVERSION",lambda:convert(SOURCE.parent/"plan-v2.json"))

    def test_readback_isolation(self):
        for version,n in (("check20-v2",480),("check10-single-v2",60)):
            r=PROJECT/"datasets"/SYN/version
            proof=read(r/"verified.json")
            self.assertEqual(sum(s["frames"] for s in proof["splits"]),n)
            self.assertFalse((r/"READY.json").exists())
            if n==60:
                self.assertEqual(["train"],[s["split"] for s in proof["splits"]])
        for version in ("check20-v1","check10-single"):
            root=PROJECT/"datasets"/SYN/version
            self.assertTrue((root/"REJECTED.json").exists() and not (root/"READY.json").exists())

    def test_split_leakage(self):
        a=dict(meta=self.m,frames=[{"sha256":"a"}],fingerprints=["00"]*16,action=[[1]*6])
        b=deepcopy(a)
        self.rejected("DUPLICATE_EPISODE",lambda:split_guard([("train",a),("test",b)]))
        b["meta"]["episode"]="ep-2"
        self.rejected("CROSS_SPLIT_GROUP",lambda:split_guard([("train",a),("test",b)]))
        b["meta"].update(session="second",family="second")
        self.rejected("CROSS_SPLIT_FRAME",lambda:split_guard([("train",a),("test",b)]))
        b["frames"][0]["sha256"]="b"
        self.rejected("NEAR_DUPLICATE_REVIEW",lambda:split_guard([("train",a),("test",b)]))

    def rec(self):
        rec=Recorder(self.m,SYN,"fault-"+uuid.uuid4().hex[:8])
        rec.begin()
        return rec

    def closed(self,rec,code):
        rec.worker.join(timeout=15)
        self.assertEqual(rec.status,4)
        self.assertFalse(rec.result["passed"])
        self.assertEqual(rec.meta["failure"],code)
        self.assertTrue((rec.path/"COMMITTED.json").is_file())
        self.rejected("ALREADY_SEALED",lambda:recover(rec.path))
        self.rejected("NOT_READY",rec.begin)

    def test_stream_loss(self):
        rec=self.rec()
        rec.watchdog(now=rec.started+1,free=20<<30)
        self.closed(rec,"TIMEOUT_frames")

    def test_low_disk(self):
        rec=self.rec()
        rec.watchdog(free=1)
        self.closed(rec,"LOW_DISK")

    def test_fault_in_rec(self):
        rec=self.rec()
        self.data["states"][0]["fresh_axes"][4]=False
        rec.add("states",self.data["states"][0])
        self.closed(rec,"ALARM_OR_STALE_AXIS")

    def test_queue_and_partial(self):
        rec=self.rec()
        for i in [0,1,2]:
            rec.add("frames",self.data["frames"][i],self.buf[i])
        self.assertEqual((rec.shadow.qsize(),rec.shadow_drops,rec.count["frames"]),(1,2,3))
        rec.note("pause")
        rec.note("continue")
        rec.stop("FAILED","intervention")
        self.closed(rec,"intervention")
        self.assertEqual(rec.result["reason"],"DISCONTINUITY")
        self.assertIn("marks.jsonl", read(rec.path/"COMMITTED.json"))

    def test_sequence_fault_during_recording(self):
        rec=self.rec()
        for i in [0,2]:
            rec.add("frames",self.data["frames"][i],self.buf[i])
        self.closed(rec,"SEQUENCE_GAP_frames")

    def test_discard(self):
        rec=self.rec()
        rec.stop("DISCARD","discard")
        self.closed(rec,"discard")
        self.assertEqual(rec.result["reason"],"NOT_MANUAL_SUCCESS")

    def test_interrupted_recovery(self):
        rec=self.rec()
        for f in [rec.image,*rec.file_handles.values()]:
            f.close()
        old=sha(rec.path/"session.json")
        result=recover(rec.path)
        self.assertFalse(result["passed"])
        self.assertEqual(sha(rec.path/"session.json"),old)
        self.assertFalse((rec.path/"COMMITTED.json").exists())

    def test_9p_no_data(self):
        from capture import read_appended
        with patch("capture.os.pread",side_effect=[OSError(errno.ENODATA,"empty"),b"next"]) as reader:
            self.assertEqual(read_appended(37,100),b"")
            self.assertEqual(read_appended(37,100),b"next")
            self.assertEqual(reader.call_args_list[0],reader.call_args_list[1])
        with patch("capture.os.pread",side_effect=OSError(errno.EIO,"disk error")):
            with self.assertRaises(OSError):
                read_appended(37,100)

    def test_bad_raw_length(self):
        item=self.data["frames"][0]
        item["length"]=1<<30
        self.rejected("JPEG_INDEX",lambda:packet_data("frames",item,SYN))

    def test_pause_does_not_hide_alarm(self):
        rec=self.rec()
        rec.note("pause")
        self.data["states"][0]["voltage_alarm"]=1
        rec.add("states",self.data["states"][0])
        self.closed(rec,"ALARM_OR_STALE_AXIS")

    def test_uncommitted_manual_review(self):
        rec=self.rec()
        for name in STREAMS:
            rec.add(name,self.data[name][0],self.buf[0] if name=="frames" else None)
        rec.freeze()
        self.assertEqual(rec.status,5)
        self.assertEqual(rec.inspect_frame(0),self.buf[0])
        self.rejected("NO_SUCH_OBSERVATION",lambda:rec.note("release",99))
        rec.stop("FAILED","drop")
        self.closed(rec,"drop")

    def test_real_plan_isolation(self):
        from plan import dataset_plan
        with self.assertRaises(ValueError):
            dataset_plan("test-"+uuid.uuid4().hex[:8],[("train",[SOURCE])])

    def test_raw_credential_block(self):
        self.tx["unfiltered"]="invalid"
        self.rejected("BAD_STREAM_FIELDS",lambda:packet_data("targets",self.tx,SYN))
        self.data["frames"][0]["camera"]["unfiltered"]="invalid"
        self.rejected("BAD_CAMERA_FIELDS",lambda:packet_data("frames",self.data["frames"][0],SYN))

    def test_real_profile_blocked(self):
        self.m.update(kind=REAL,safety_reviewed=False)
        self.rejected("CAPTURE_BLOCKED",lambda:control_profile(self.m))

    def test_escape(self):
        with self.assertRaises(ValueError):
            inside(PROJECT/"docs/../../../escape",PROJECT/"raw")

    def test_training_denied(self):
        plan=read(TEMPLATE)
        self.rejected("NO_TRAIN_AUTHORIZATION",lambda:check_plan(plan))
        plan["version"]="check20-v2"
        self.rejected("REAL_READY_REQUIRED",lambda:real_dataset(plan))
        plan["max_steps"]=21
        self.rejected("TRIAL_BUDGET",lambda:check_plan(plan,authorized=False))

    def test_comparison_shape(self):
        self.assertTrue(validate(self.ck))
        self.ck["checkpoints"][1]["pred"].pop()
        self.rejected("BAD_PREDICTION",lambda:validate(self.ck))

    def test_comparison_order(self):
        self.ck["checkpoints"][1]["step"]=0
        self.rejected("BAD_PREDICTION",lambda:validate(self.ck))

    def test_comparison_nonfinite(self):
        self.ck["checkpoints"][1]["pred"][0][2]=float("inf")
        self.rejected("BAD_PREDICTION",lambda:validate(self.ck))

    def test_event_real_dt(self):
        a=np.zeros((3,6)); a[0,-1]=1
        b=a.copy(); b[1,-1]=1
        result=metrics(a,b,[0,.05,.113])
        self.assertEqual(result["events"]["close"]["error_ms"],63)
        self.assertEqual(result["endpoint_abs_rad"],[0]*6)
        self.assertEqual(result["events"]["release"]["status"],"NO_TARGET_EVENT")


def main():
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Safety)
    names=[t._testMethodName for t in suite]
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    failed={t._testMethodName:err for t,err in result.failures+result.errors}
    write(RESULT,dict(kind=SYN,tests=names,passed=result.wasSuccessful(),count=result.testsRun,
                       failed=failed,weight_updates=0,**LOCK))
    print(RESULT)
    raise SystemExit(0 if result.wasSuccessful() else 1)


if __name__=="__main__":
    main()
