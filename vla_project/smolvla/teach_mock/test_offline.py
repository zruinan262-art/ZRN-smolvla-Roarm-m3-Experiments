"""002 · MVP 新增接口与故障注入。没有设备驱动、真实连接或训练入口。"""
from __future__ import annotations
from m2 import *
import ast
import io
import math
import sys
import unittest
from unittest.mock import patch
from queue import Queue
from types import SimpleNamespace
from copy import deepcopy
from http.client import HTTPConnection
import threading
from protocol import Clock, physical, CFG
from sampling import simulate, evaluate_feedback
from mock_axes import MemorySink, candidate, evaluate, rad, START
from scene import Geometry
from sdk_io import read_curve, checked, PIN, parse_wire
from serial_audit import PassiveFramer, fake_bytes
from drag import Capture, review_marks, test_bounds, UNLABELED
from drag_demo import sealed
from station import Station, server, LEASE
from session_store import LogWriter, check_session, INDEX, LIVE, recover

TEST_EPISODES=[]


class Contracts(unittest.TestCase):
    def test_sdk_lock(self):
        for p in PIN["files"]:
            self.assertTrue(checked(p))
        data=read(OUT/"sdk.json")
        self.assertEqual(data["lock"],PIN)
        self.assertEqual(set(data["methods"]),{"drag_teach_start","drag_teach_replay","torque_set","joints_radian_get"})
        self.assertFalse(data["constructor_called"] or data["transport_imported"])

    def test_serial_split_merge_and_zero_proof(self):
        line=fake_bytes([0.,.1,1.7,.2,0.,2.6])
        f=PassiveFramer()
        for value in line:
            f.feed(bytes([value]))
        f.feed(line+line);f.finish()
        self.assertEqual(len(f.samples),3)
        self.assertTrue(all(not x["qualifies_as_fresh"] and x["actual_target"] is None for x in f.samples))
        self.assertTrue(read(OUT/"serial.json")["burst"]["older_line_not_returned"])

    def test_serial_damaged_packet_alarm_and_legacy_signature(self):
        f=PassiveFramer()
        for s in (b"boot\r\n",b"a"*2050+b"\r\n",b'{"T":1051,"T":1051}\n',b'{"ok":1}\n',
                  fake_bytes([0.,0.,1.,.2,math.pi,0.]),fake_bytes([0.,0.,1.,.2,0.,2.9]).replace(b"2.9",b"NaN"),
                  b'{"T":105'):
            f.feed(s)
        f.finish()
        self.assertEqual(len(f.samples),0)
        self.assertEqual(set(f.rejected),{"UNPARSEABLE","DUP_KEY","LINE_TOO_LONG","NOT_FEEDBACK","TRUNCATED",
                        "HISTORICAL_J5_J6_SIGNATURE","MISSING_OR_NONFINITE"})

    def test_wire_and_sdk_only_one_flip(self):
        raw=[.1,.2,1.4,.3,.1,2.5]
        x=parse_wire(raw)
        self.assertAlmostEqual(x[5],math.pi-2.5)
        self.assertTrue((physical(x,"sdk_open_rad")==physical(raw,"wire_rad")).all())
        for bad in (raw[:-1],[math.nan]*6,[False]*6,[math.inf]*6,[],None):
            with self.assertRaises(ValueError):
                parse_wire(bad)

    def test_sdk_json_invalid_or_label_leak(self):
        a=dict(timestamped=3.,radians=[1]*6)
        for b in (a,dict(a,timestamped=1.),dict(a,timestamped=True),dict(a,timestamped=math.nan),
                  dict(a,timestamped=4.,radians=[1]*5),dict(a,timestamped=4.,action=[0]*6)):
            with self.assertRaises(ValueError):
                read_curve([a,b])

    def test_replay_schedule_and_sample_hz(self):
        d=read(OUT/"sdk.json")
        self.assertEqual([x["simulated_hz"] for x in d["mock_feedback_rate"]],[20.,13.33333,10.,10.])
        self.assertTrue(all(x["blocked_requests"][0]["before_read"]==0 for x in d["mock_feedback_rate"]))
        self.assertTrue(d["default_http_capture_blocked"] and d["reused_stopped_instance_empty"])
        self.assertEqual(d["stationary"]["sum_sleep_s"],0)
        self.assertEqual(d["two_moving_axes"]["sum_sleep_s"],.1)
        self.assertEqual(d["synthetic_replay_schedule"]["inter_axis_dispatch_ms"]["n"],18)
        self.assertFalse(d["automatic_replay_allowed"])

    def test_no_device_or_training_imports(self):
        deny={"serial","roarm_sdk","rclpy","requests","aiohttp","torch","transformers","train_gate","finetune"}
        for name in ("station","drag","session_store","sdk_io","sdk_bench","drag_demo","serial_audit"):
            tree=ast.parse((SOURCE/(name+".py")).read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.ImportFrom):
                    self.assertNotIn(node.module.split(".")[0],deny)
                if isinstance(node,ast.Import):
                    self.assertFalse({x.name.split(".")[0] for x in node.names}&deny)
                if name in ("station","drag","session_store") and isinstance(node,ast.Attribute):
                    self.assertNotIn(node.attr,{"VideoCapture","Serial","drag_teach_start","drag_teach_replay",
                            "torque_set","joint_radian_ctrl","joints_radian_ctrl","gripper_mode_set","unlock"})
        script=(ROOT/"smolvla/offline_prep/model_core.py").read_text()
        self.assertIn('p.requires_grad and ".lm_expert." in name',script)
        self.assertTrue(read(ROOT/"smolvla/offline_prep/trial.template.json")["only_expert"])

    def test_no_forged_training_targets(self):
        result=read(OUT/"drag.json")
        folder,rows,images=sealed(result)
        self.assertEqual(len(images),len(rows))
        self.assertFalse((folder/"targets.jsonl").exists())
        self.assertTrue(all(not set(row)&{"target","action","mock_target_rad","action_rad","sent_ns"} for row in rows))
        curve=read_curve(read(P/result["sdk_export"]["path"]))
        self.assertEqual([x["radians"] for x in curve],[x["state_rad"] for x in rows])
        for k,v in [("actual_targets",1),("training_eligible",True),("kind","REAL"),("action_label","INFERRED")]:
            with self.assertRaises(ValueError):
                sealed(dict(result,**{k:v}))
        self.assertEqual(read(OUT/"proxy.json")["pseudo_labels_exported"],0)
        self.assertFalse((DS/"READY.json").exists())

    def test_nonfinite_modified_and_out_of_order_mock(self):
        src=dict(**candidate(list(START)),verdict="MOCK_ONLY",moveit="SAMPLED_CLEAR_DIAGNOSTIC",
                 real_motion_approved=False,clipped=False)
        sink=MemorySink()
        for k,val in [("clipped",True),("moveit","PENDING"),("canonical_rad",[0.]*6),
                ("wire_model_rad",[math.nan]*6),("counts",[0]*7),("real_motion_approved",True)]:
            with self.assertRaises(ValueError):
                sink.commit(dict(src,**{k:val}),0,10)
        self.assertIsNone(sink.commit(src,0,10)["real_tx"])
        with self.assertRaises(ValueError):
            sink.commit(src,0,10)

    def test_real_moveit_offline_collision_and_limits(self):
        q=rad(START)
        with Geometry() as scene:
            for other,why in [([0.,1.,2.,.5,0.,.3],"MOVEIT_COLLISION"),([0.,0.,0.,0.,0.,2.],"JOINT_LIMIT"),
                              ([math.nan,0.,0.,0.,0.,.2],"NONFINITE_TARGET")]:
                with self.assertRaisesRegex(ValueError,why):
                    scene.path(other,other,.05,other)
            with self.assertRaisesRegex(ValueError,"SPEED_LIMIT"):
                scene.path(q,[q[0]+.01,*q[1:]],.05,q)
            with self.assertRaisesRegex(ValueError,"TRACKING_ERROR"):
                scene.path(q,q,.05,[q[0]+.08,*q[1:]])
            for kwargs in (dict(alarm=True),dict(fresh_axes=[True]*5+[False])):
                with self.assertRaises(ValueError):
                    evaluate(scene,START,list(START),q,20,**kwargs)

    def test_transport_rejection(self):
        stored=read(OUT/"sampling.json")["results"]
        for rate in (10,20):
            self.assertEqual(stored["USB_SERIAL-"+str(rate)]["fresh_hz"],rate)
            self.assertFalse(stored["USB_FAULTS-"+str(rate)]["uniform_usable"])
            for mode in ("HTTP_QUERY_WS_REPLY","WS_PASSIVE"):
                self.assertEqual(stored[mode+"-"+str(rate)]["fresh_frames"],0)

    def test_freshness_static_angles_and_stale_axis(self):
        rows,a,n=simulate("USB_SERIAL",20)
        chunk=deepcopy(rows[:4])
        self.assertEqual(evaluate_feedback(chunk,a,20,4)["fresh_frames"],4)
        chunk[1]["axis_seq"][5]=0
        chunk[2]["axis_ok"][1]=False
        chunk[3]["alarm"]=True
        r=evaluate_feedback(chunk,a,20,4)
        self.assertEqual(r["fresh_frames"],1)
        self.assertEqual(r["rejected"],{"STALE_AXIS":1,"AXIS_FAILED":1,"ALARM_OR_UNKNOWN":1})

    def test_bad_clock_and_pair(self):
        rows,a,n=simulate("USB_SERIAL",20)
        with self.assertRaises(ValueError):
            Clock.fit([a[0],a[1],a[0]])
        with self.assertRaises(ValueError):
            Clock.fit([[p,x-9*MS,y+9*MS] for p,x,y in a])
        rows[1]["camera_host_ns"]=rows[1]["decision_ns"]-MS
        rows[2]["camera_host_ns"]=rows[2]["decision_ns"]+MS
        result=evaluate_feedback(rows[:3],a,20,3)
        self.assertEqual(result["rejected"],{"NON_CAUSAL":1,"SYNC_SKEW":1})

    def test_occlusion_open_interval_and_malformed_marks(self):
        make=lambda i,c:dict(event=c,frame=i)
        self.assertEqual(review_marks([make(3,"HIDDEN")],18)["masked_inclusive"],[[3,17]])
        for ev in ([make(0,"VISIBLE")],[make(7,"HIDDEN"),make(6,"VISIBLE")],[make(18,"FAIL")],
                   [make(0,"TORQUE")],[make(1,"HIDDEN"),make(3,"HIDDEN")]):
            with self.assertRaises(ValueError):
                review_marks(ev,18)

    def test_fault_on_low_space_queue_or_jpeg(self):
        with patch("m2.shutil.disk_usage",return_value=SimpleNamespace(free=1024)):
            with self.assertRaisesRegex(ValueError,"LOW_DISK"):
                guard_free()
        log=LogWriter.__new__(LogWriter)
        log.closing=threading.Event();log.error="";log.q=Queue(maxsize=1)
        self.assertTrue(log.log("events",{}))
        self.assertFalse(log.log("events",{}))
        self.assertEqual(log.error,"LOG_BACKPRESSURE")
        with self.assertRaises(ValueError):
            jpeg(io.BytesIO(b"abc"),dict(sha256=digest(b"abd"),offset=0,length=3))
        for x in ("../exit","/tmp/not_allowed","one/two","..",""):
            with self.assertRaises(ValueError):
                subpath(LIVE,x)


class LocalOnly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.st=Station()

    @classmethod
    def tearDownClass(cls):
        cls.st.close()

    def test_source_detects_the_legacy_j5_j6_raw_signature(self):
        r,img,jpg=self.st.source.sample(0)
        r["wire_rad"][-2:]=[math.pi,0.]
        r["state_rad"]=parse_wire(r["wire_rad"])
        self.assertIn([0,"HISTORICAL_J5_J6_SIGNATURE"],test_bounds([r],self.st.source.ctrl))
        s=self.st.source
        r["axis_ns"][0]=0
        img["camera"]["sample_sequence"]=-1
        again,frame,_=s.sample(0)
        self.assertNotEqual(again["wire_rad"],r["wire_rad"])
        self.assertGreater(again["axis_ns"][0],0)
        self.assertEqual(frame["camera"]["sample_sequence"],0)
        with patch.dict(s.states[0],overcurrent=True):
            with self.assertRaisesRegex(ValueError,"ABNORMAL_SAMPLE"):
                s.sample(0)
        with patch.dict(s.frames[0],sha256="bad"):
            with self.assertRaisesRegex(ValueError,"IMAGE_CHANGED"):
                s.sample(0)

    def test_http_origin_host_and_route_restriction(self):
        with server(self.st,0) as http:
            worker=threading.Thread(target=http.serve_forever,kwargs={"poll_interval":.04})
            worker.start()
            def code(path,method="GET",body=None,headers={}):
                con=HTTPConnection("127.0.0.1",http.server_port,timeout=4)
                try:
                    con.request(method,path,body=body,headers=headers)
                    response=con.getresponse()
                    response.read()
                    return response.status
                finally:
                    con.close()
            try:
                self.assertEqual(http.server_address[0],"127.0.0.1")
                self.assertEqual(code("/status"),200)
                self.assertEqual(code("/status",headers={"Host":"bogus.invalid"}),403)
                self.assertEqual(code("/session","POST",b"{}"),403)
                self.assertEqual(code("/preview/drag-123456789abc/3"),404)
                self.assertEqual(code("/../cache"),404)
                self.assertEqual(code("/replay/SYNTHETIC_TEST.webm",headers={"Range":"bytes=0-33"}),206)
                self.assertEqual(code("/replay/SYNTHETIC_TEST.webm",headers={"Range":"bytes=30000000-"}),416)
                for k in ("torque","arm","unlock","replay","drive","train","real","infer"):
                    self.assertEqual(code("/"+k,"POST",b"{}"),403)
                meta={"Origin":"http://"+http.local,"X-Recorder":"drag-observe","Content-Type":"application/json"}
                self.assertEqual(code("/session","POST",b'{"op":"START","source":"real"}',meta),409)
            finally:
                http.shutdown()
                worker.join()

    def test_lost_client_lease_repeated_wrong_scope_and_latched_stop(self):
        s=self.st
        old=s.snapshot()["ticket"]
        req=dict(op="START",client="a"*32,scope=old,seq=1,frame=0)
        episode=s.op(req)["episode"]
        TEST_EPISODES.append(episode)
        deadline=time.monotonic()+3
        while s.snapshot()["recorded"]<3 and time.monotonic()<deadline:
            time.sleep(.02)
        self.assertGreaterEqual(s.snapshot()["recorded"],3)
        with self.assertRaises(ValueError):
            s.op(req)
        req=dict(req,op="HEARTBEAT",scope=episode,seq=2)
        s.op(req)
        for patchval in [dict(seq=1),dict(seq=2),dict(scope=old,seq=3),dict(client="b"*32,seq=3),
                         dict(op="JOG",seq=3),dict(op="HIDDEN",frame=8888,seq=3)]:
            with self.assertRaises(ValueError):
                s.op(dict(req,**patchval))
        with s.lock:
            s.last-=LEASE+1
            with self.assertRaisesRegex(ValueError,"EXPIRED_SESSION"):
                s.op(dict(req,seq=4,op="GRIP_MARK"))
        s.worker.join(timeout=15)
        snap=s.snapshot()
        self.assertEqual(snap["state"],"SAVED")
        self.assertEqual(snap["result"]["reason"],"NO_HEARTBEAT")
        self.assertFalse(snap["result"]["training_eligible"])
        for event in ("STOP","HEARTBEAT","RELEASE_MARK","START"):
            with self.assertRaises(ValueError):
                s.op(dict(req,op=event,seq=8))
        self.assertEqual(s.snapshot()["recorded"],snap["recorded"])
        self.assertTrue(check_session(LIVE/episode)["readback"])
        self.assertTrue(recover(episode)["readback"])


def main():
    started=time.monotonic()
    suite=unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    names=[str(x) for group in suite for x in group]
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    record=dict(**FLAGS,id=ID+".5/DRAG-F",n=result.testsRun,passed=result.wasSuccessful(),cases=names,
        failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
        test_episodes=TEST_EPISODES,seconds=round(time.monotonic()-started,3))
    if not result.wasSuccessful():
        fresh(M/(next_id("failed-tests")+".json"),record)
        raise SystemExit(1)
    fresh(OUT/"tests.json",record)

if __name__=="__main__":
    main()
