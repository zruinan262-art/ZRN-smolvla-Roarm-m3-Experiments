"""002.1 · 无设备 SDK 行为测试。四个接口由已核对的源函数提供，只有虚拟时钟和内存文件。"""
from __future__ import annotations

import ast
import io
import math
from types import SimpleNamespace
from contextlib import nullcontext
from collections import Counter
from m2 import *
from sdk_io import PIN, REV, UP, checked, extract, parse_wire, read_curve
from protocol_audit import FW, SDK
from sampling import stats


class Timer:
    def __init__(self):
        self.now=0.
    def time(self):
        return self.now
    def sleep(self,duration):
        check(0<=duration<=1.,"UNEXPECTED_DELAY")
        self.now+=duration


class NoInput:
    def __init__(self,target):
        self.daemon=False
    def start(self):
        pass


class InMemory:
    """隔离相机、终端、网络、串口、文件系统。任何下行调用只累加次数和时刻。"""
    type="roarm_m3"
    gripper_type="angular_direct"
    host=None
    def __init__(self,q,n=1,latency=.032):
        self.file=io.StringIO()
        self.timer=Timer()
        self.values=q
        self.reads=0
        self.latency=latency
        self.n=n
        self.stop_flag=False
        self.blocks=[]
        self.points=[]
        self.printed=0
        def capture(*args):
            self.printed+=1
        safe={f.__name__:f for f in (min,abs,float,int,isinstance,len,list,range,zip,Exception,FileNotFoundError)}
        scope=dict(__builtins__=safe,open=self.open,print=capture,time=self.timer,json=json,
                   threading=SimpleNamespace(Thread=NoInput),JsonCmd=SimpleNamespace(TORQUE_SET=210))
        self.ranges=extract("roarm","roarm",{"drag_teach_start","drag_teach_replay"},scope)
        self.ranges.update(extract("generate","CommandGenerator",{"joints_radian_get","torque_set"},scope))
        check(len(self.ranges)==4,"SDK_INCOMPLETE")
        for name in self.ranges:
            setattr(self,name,scope[name].__get__(self))
    def open(self,path,mode):
        check(path=="ram" and mode in ("w","r"),"RAM_ONLY")
        self.file.seek(0)
        if mode=="w":
            self.file.truncate()
        return nullcontext(self.file)
    def listen_for_input(self):
        raise AssertionError("NO_TERMINAL")
    def calibration_parameters(self,**kw):
        check(kw==dict(roarm_type=self.type,gripper_type=self.gripper_type,cmd=0),"TORQUE_REQUEST_UNEXPECTED")
    def _mesg(self,genre,flag):
        check((genre,flag)==(210,0),"UNEXPECTED_OUTPUT")
        self.blocks.append(dict(at_s=self.timer.now,before_read=self.reads,result="REQUEST_INTERCEPTED_NO_IO"))
        return None
    def feedback_get(self):
        self.timer.sleep(self.latency)
        value=self.values[self.reads%len(self.values)]
        self.reads+=1
        if self.reads>=self.n:
            self.stop_flag=True
        return value if value is None or value==-1 else [None]*4+value
    def joint_radian_ctrl(self,**kw):
        self.points.append((self.timer.now,kw))
    def trial(self,records):
        self.file=io.StringIO(json.dumps(records,allow_nan=False))
        self.drag_teach_replay("ram")
        return self.points


def capture_test(q,fps,latency):
    unit=InMemory(q,100,latency)
    unit.drag_teach_start("ram",sample_hz=fps)
    got=read_curve(json.loads(unit.file.getvalue()))
    check([r["radians"] for r in got]==q[:100] and len(unit.blocks)==1 and
          unit.blocks[0]["before_read"]==0,"SDK_CAPTURE")
    hz=(len(got)-1)/(got[-1]["timestamped"]-got[0]["timestamped"])
    check(abs(hz-min(fps,1/latency))<.0001,"SDK_RATE")
    return dict(requested_hz=fps,assumed_read_ms=latency*1000,simulated_hz=round(hz,5),
                observations=len(got),blocked_requests=unit.blocks)


def replay_test(q):
    # 只对合成向量做离散事件模拟。既无真实输入文件选项，也不会生成串口报文或可执行计划。
    items=[dict(timestamped=i/20,radians=x) for i,x in enumerate(q)]
    test=InMemory(q)
    points=test.trial(items)
    cursor=0
    spread=[]
    lag=[]
    active=Counter()
    last=q[0].copy()
    for a,b in zip(items,items[1:]):
        dt=b["timestamped"]-a["timestamped"]
        axes=[k for k in range(6) if int((b["radians"][k]-a["radians"][k])/dt*2048/3.1415926)]
        active[len(axes)]+=1
        at=[]
        for k in axes:
            ts,record=points[cursor]
            cursor+=1
            check(record["joint"]==k+1 and record["radian"]==b["radians"][k],"SDK_SEQUENCE")
            at.append(ts)
            lag.append(1000*(ts-b["timestamped"]))
            last[k]=record["radian"]
        if len(at)>1:
            spread.append(1000*(at[-1]-at[0]))
    check(cursor==len(points),"SDK_COUNT")
    return dict(source="SYNTHETIC_TEST_only",frames=len(items),intended_span_s=items[-1]["timestamped"],
                sum_sleep_s=round(test.timer.now,6),joint_calls_intercepted=cursor,active_axes_histogram=dict(active),
                scheduling_offset_ms=stats(lag),max_abs_scheduling_offset_ms=round(max(map(abs,lag),default=0),5),
                inter_axis_dispatch_ms=stats(spread),first_pose_sent=False,
                last_numeric_target_error_rad=max(abs(x-y) for x,y in zip(last,q[-1])),
                transport_delay_assumed_ms=0,physical_tracking_error="NOT_VERIFIED")


def main():
    for rel in PIN["files"]:
        checked(rel)
    version=checked("roarm_sdk/__init__.py")
    check('"0.1.1"' in version and '"0.1.0"' in (SDK/"__init__.py").read_text(),"VERSION_CHANGED")
    old=(SDK/"roarm.py").read_text()
    check("def drag_teach_start(self, filename):" in old and "self.torque_set(cmd=0)" in old
          and "time.sleep(time_diff)" in old,"LOCAL_VERSION")
    current=checked("roarm_sdk/roarm.py")
    shared=checked("roarm_sdk/common.py")
    firmware=(FW/"RoArm-M3_module.h").read_text()
    dispatch=(FW/"uart_ctrl.h").read_text()
    defs=(FW/"json_cmd.h").read_text()
    check("TORQUE_SET = 210" in shared and "GRIPPER_MODE_SET = 222" in shared
          and "def handle_gripper_mode_set" in shared and '"name": "boot", "step":' in shared
          and "CMD_APPEND_STEP_JSON 222" in defs and "case CMD_APPEND_STEP_JSON:" in dispatch
          and "case CMD_TORQUE_CTRL: servoTorqueCtrl(254," in dispatch and
          "servoTorqueCtrl1(" not in dispatch and "void Move_to_location()" in firmware and
          firmware.index("Move_to_location();")<firmware.index("st.EnableTorque(servoID, enableCMD);",
                       firmware.index("void servoTorqueCtrl(")) and "RoArmM3_wristTorqueCtrl(inputE)" in firmware
          and "RoArmM3_rollTorqueCtrl(inputE)" in firmware,"FIRMWARE_REVIEW")
    states=records(EP/"states.jsonl")
    check(all(x["kind"]==K and x["source"]=="VIRTUAL_ENCODERS" for x in states),"SYNTHETIC_ONLY")
    q=[parse_wire(x["positions_rad"]) for x in states]
    check(all(max(abs(a-b) for a,b in zip(u,s["state_rad"]))<1e-12
              for u,s in zip(q,records(EP/"sensors.jsonl"),strict=True)),"SDK_PARSE")
    http=InMemory(q)
    http.host="HTTP_STUB"
    http.drag_teach_start("ram")
    check(not http.blocks and not http.reads and not http.file.getvalue(),"HTTP_UNEXPECTED")
    bad=InMemory([-1,None,[.1],q[0]],4)
    bad.drag_teach_start("ram")
    malformed=json.loads(bad.file.getvalue())
    check(len(malformed)==2 and malformed[0]["radians"]==[.1],"SHORT_LIST_DETECTED")
    bad.drag_teach_start("ram")
    check(json.loads(bad.file.getvalue())==[] and bad.reads==4,"STOP_REUSE")
    times=[capture_test(q,fps,delay) for fps in (20,10) for delay in (.032,.075)]
    tiny=replay_test([[0.]*6,[.01,.01,0.,0.,0.,0.]])
    hold=replay_test([[0.]*6,[0.]*6])
    check(tiny["sum_sleep_s"]==.1 and hold["sum_sleep_s"]==0,"SDK_SLEEP")
    res=dict(**FLAGS,id=ID+".1/DRAG-A",upstream="https://github.com/"+PIN["repo"]+"/tree/"+REV,
          lock=PIN,verified_blobs=len(PIN["files"]),upstream_version="0.1.1",installed_sdk="0.1.0",
          installed_sdk_unchanged=True,source_sha256={k:sha(UP/k) for k in PIN["files"]},
          methods=bad.ranges,constructor_called=False,transport_imported=False,
          getter_samples=len(q),mode="angular_direct",mock_feedback_rate=times,
          default_http_capture_blocked=True,unchecked_short_list=True,nonlist_skipped=2,
          reused_stopped_instance_empty=True,torque_attempt_before_reused_capture=True,
          two_moving_axes=tiny,stationary=hold,synthetic_replay_schedule=replay_test(q),
          firmware_example="0.84",actual_board="NOT_VERIFIED",per_joint_public_enable="NOT_FOUND_IN_REVIEWED_API",
          before_global_torque_off="Move_to_location",j6_hold_when_j1_to_j5_off="NOT_VERIFIED",
          boot_side_effect_222=["SDK_GRIPPER_MODE_SET","FIRMWARE_CMD_APPEND_STEP_JSON","boot","T1_NOT_CONFIRMED_ON_M3"],
          automatic_replay_allowed=False,training_eligible=False)
    fresh(OUT/"sdk.json",res)
    print("PASS",res["verified_blobs"],res["methods"],res["synthetic_replay_schedule"])


if __name__=="__main__":
    main()
