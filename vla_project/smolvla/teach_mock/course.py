"""002.6 一次可复核的虚构入筐场景。时间来自离散仿真，真实状态、回执和下发文件保持空。"""
from __future__ import annotations

from m2 import *
from scene import Geometry,report
from camera_mock import SimulatorCamera,fk,tcp,reference_ball,basket,START,PICK,DROP,RADIUS
from mock_axes import U, MemorySink, rad, wire, response, candidate, evaluate, advance
from protocol import STAGES, STREAMS, TX, processor
from intake import seal_raw
from sampling import evaluate_feedback
import numpy as np
import math

FPS=20
DELTA=NS//FPS
PHASES={"start":"起始静止","approach":"接近红球","close":"合爪","lift":"抬升","carry":"搬运",
        "over_basket":"左筐上方","release":"释放","retained":"留在筐内","clear":"夹爪撤离","end":"结束静止"}
EXTRA=("operator","computed","approved","mock_writes","mock_receipts","sensors","world",
       "real_writes","real_ack","real_feedback")
SINK_OFFSET=8*NS


def schedule():
    # 每一行是虚拟操作者的一条输入。无运动意图期间由用例显式请求一次独立的模拟保持写入。
    # 交互记录台不调用这条脚本，手动松开不会自动触发保持或续动。
    events=[]; marks={}
    def stage(name):
        marks[name]=len(events)
    def wait(n):
        for _ in range(n):
            events.append(("hold",6,0))
    def move(axis,delta):
        check(delta%3==0,"COARSE")
        for j in range(abs(delta)//3):
            events.append(("hold" if j else "down",axis,1 if delta>0 else -1))
        events.append(("up",axis,0))
    stage("start");wait(24)
    stage("approach")
    for axis in [5,4,3,2]:
        move(axis,PICK[axis-1]-START[axis-1])
    wait(9)
    stage("close");move(6,-162);wait(8)
    stage("lift")
    for axis in [2,3,4]:
        move(axis,DROP[axis-1]-PICK[axis-1])
    wait(5)
    stage("carry");move(1,DROP[0]-PICK[0])
    stage("over_basket");wait(14)
    stage("release");move(6,162)
    stage("retained");wait(12)
    stage("clear");move(2,-63);move(3,-36)
    wait(29)
    stage("end");wait(1)
    return events,marks


class VirtualBall:
    """抓住条件仅为几何近似。释放后采用重力、一次弱回弹和落底检测，不作动力学验证。"""
    def __init__(self):
        self.p=reference_ball()
        self.mode="REST"
        self.vz=0.
        self.contact={}
        self.offset=None
        self.bounces=0

    def update(self,q,k,dt):
        tool=tcp(q)
        left=basket()
        if self.mode=="REST" and np.linalg.norm(tool-self.p)<.012 and q[5]<=.535:
            self.offset=self.p-tool
            self.mode="GRASP_PROXY"
            self.contact["grasp"]=k
        elif self.mode=="GRASP_PROXY":
            self.p=tool+self.offset
            self.p[2]=max(RADIUS,self.p[2])
            if self.p[2]>RADIUS+.015:
                self.contact.setdefault("off_table",k)
            if q[5]>.63:
                self.mode="FREE"
                self.contact["release"]=k
        elif self.mode=="FREE":
            inside=abs(self.p[0]-left[0])<.037 and abs(self.p[1]-left[1])<.03
            ground=RADIUS+(left[2] if inside else 0)
            for _ in range(10):
                ds=dt/10
                self.p[2]+=self.vz*ds-.5*9.81*ds*ds
                self.vz-=9.81*ds
                if self.p[2]<=ground:
                    self.p[2]=ground
                    if not self.bounces:
                        self.bounces=1
                        self.vz*=-.16
                    else:
                        self.vz=0.
                        self.mode="IN_LEFT" if inside else "MISSED"
                        self.contact["rest"]=k
                        break
        return self.p.copy()


def anchors(n):
    last=3*NS+n*DELTA
    return {name:[[t+offset,t-250000,t+250000] for t in (NS,(NS+last)//2,last)]
            for name,offset in (("windows",3*NS),("controller",SINK_OFFSET),("phone",12*NS))}


def run():
    guard_free()
    check(not RAW.exists() and not DS.exists(),"NEW_RUN_REQUIRED")
    EP.mkdir(parents=True)
    demo,marks=schedule()
    start_utc=utc()
    n=len(demo); sync=anchors(n)
    cam=SimulatorCamera(828)
    sink=MemorySink()
    obj=VirtualBall()
    ticks=list(START)
    actual=rad(START)
    log={k:[] for k in (*STREAMS,*EXTRA)}
    max_fk=0.
    started=time.monotonic()
    geometry_ms=[]
    with Geometry() as scene, (EP/"frames.mjpg").open("xb") as stream:
        for k,(evt,axis,direction) in enumerate(demo):
            if k%80==0:
                guard_free()
                print("MOCK",k,"/",n,obj.mode,flush=True)
            name=next(key for key in reversed(STAGES) if k>=marks[key])
            t=2*NS+DELTA*k
            # 先采样。模拟编码器取整，静止或量化后允许相同角度，轴序号与采样时刻独立前进。
            actual=response(actual,rad(ticks),1/FPS)
            q=[round(value/U)*U for value in actual]
            ball=obj.update(q,k,1/FPS)
            cam_ns=t-18*MS+round(math.sin(.21*k)*1.4*MS)
            state_ns=t-14*MS+round(math.sin(.31*k)*1.1*MS)
            measured=[state_ns+SINK_OFFSET+i*420000 for i in range(6)]
            rx=t-5*MS+round(math.cos(.27*k)*.5*MS)
            jpg=cam.jpeg(q,ball,k)
            f=dict(kind=K,seq=k,host_rx_ns=cam_ns+9*MS,sha256=digest(jpg),offset=stream.tell(),length=len(jpg),
                   camera=dict(stream_id="virtual-front",monotonic_ns=cam_ns+3*NS,sample_sequence=k,
                               wall_ns=1797500000000000000+cam_ns))
            stream.write(jpg)
            log["frames"].append(f)
            log["states"].append(dict(kind=K,seq=k,controller_ns=measured[0],received_monotonic_ns=rx,
                     positions_rad=wire(q),overcurrent=False,overtemperature=False,voltage_alarm=0,
                     fresh_axes=[True]*6,source="VIRTUAL_ENCODERS"))
            log["sensors"].append(dict(kind=K,msg="mock_sample",sequence=k,axis_seq=[k]*6,axis_ok=[True]*6,
                     axis_ns=measured,state_rad=q,host_rx_ns=rx,decision_ns=t,
                     camera_host_ns=cam_ns,camera_bound_ns=250000,alarm=False))
            phone=dict(kind=K,seq=k,phone_ns=t+12*NS-27*MS,event=evt,axis=axis,direction=direction)
            log["intent"].append(phone)
            log["operator"].append(dict(**phone,gear="low",host_rx_ns=t-19*MS,origin="VIRTUAL_OPERATOR",
                       phase=name,request="JOG" if direction else "EXPLICIT_MOCK_HOLD"))
            nxt=advance(ticks,axis,direction,"low",FPS) if direction else ticks.copy()
            computed=candidate(nxt)
            log["computed"].append(dict(kind=K,seq=k,decision_ns=t,previous=rad(ticks),**computed))
            beg=time.perf_counter()
            approved=evaluate(scene,ticks,nxt,q,FPS)
            geometry_ms.append(1000*(time.perf_counter()-beg))
            err=np.max(abs(tcp(rad(nxt))-approved["tcp_m"]))
            max_fk=max(max_fk,float(err))
            check(err<1e-8,"CAMERA_MOVEIT_MISMATCH")
            log["approved"].append(dict(kind=K,seq=k,checked_ns=t+2*MS,**approved))
            sent=t+3*MS+round(.5*MS*(1+math.sin(.13*k)))
            receipt=sink.commit(approved,k,sent,None if k%17==0 else 2*MS)
            log["mock_writes"].append({key:v for key,v in receipt.items() if "ack" not in key})
            log["mock_receipts"].append({key:v for key,v in receipt.items() if "ack" in key or key in ("kind","seq")})
            # 仅在内存写入成功后才产生 001 合成域的标签。这里的 TX 代表 001 仿真格式，非实机发送。
            tx=dict(kind=K,mock_only=True,seq=k,source=TX,decision_ns=t+SINK_OFFSET,
                    sent_ns=receipt["mock_write_ns"]+SINK_OFFSET,host_rx_ns=sent+4*MS,
                    intent_seq=k,ids=list(range(11,18)),write_complete=True,bounded_seq=k,
                    bounded_counts=approved["counts"],sent_counts=receipt["sent_counts"],ack=receipt["mock_ack"])
            if receipt["mock_ack_ns"] is not None:
                tx.update(ack_ns=receipt["mock_ack_ns"]+SINK_OFFSET,ack_seq=k)
            log["targets"].append(tx)
            log["world"].append(dict(kind=K,seq=k,phase=name,mode=obj.mode,
                         tool_m=tcp(q).tolist(),ball_m=ball.tolist(),basket_m=basket().tolist(),
                         state_rad=q,action_rad=receipt["mock_target_rad"],t_s=k/FPS))
            ticks=nxt
        count=scene.count
        stream.flush()
        os.fsync(stream.fileno())
    check(obj.mode=="IN_LEFT" and marks["close"]<obj.contact["grasp"]<marks["lift"]<
          obj.contact["off_table"]<marks["carry"]<marks["release"]<obj.contact["release"]<
          obj.contact["rest"]<marks["retained"]<marks["clear"],"INCOMPLETE_DEMO")
    for name,items in log.items():
        lines(EP/(name+".jsonl"),items)
    meta=dict(id=ID,**FLAGS,schema="m3s.capture.v1",episode=EP.name,session="virtual-session",family="mock-ball-left",
          run_id=RUN,utc=start_utc,fps=FPS,clock="WSL_HOST_MONOTONIC",time_model="SYNTHETIC_VIRTUAL_HOST",
          anchors=sync,task=TASK,basket="physical_left",robot="RoArm-M3-S",camera="CAM-001",processor=processor(),
          ball_position="virtual-right",lighting="SYNTHETIC_TEST",camera_settings=dict(resolution=[1920,1080],
           source=K,renderer="software orthographic URDF",virtual_only=True),order=NAMES,outcome="SUCCESS",
          failure="",interruptions=[],interventions=[],status="CLOSED",markers=marks,state_domain="wire_rad",
          action_source=TX,semantics="SIMULATED_BUS_WRITE_ONLY",initial_wire_rad=log["states"][0]["positions_rad"],
          review=dict(target_visible=True,lift_confirmed=True,left_retained=True,clear=True),
          visual_criterion="fixture geometry only",hardware_commands=0,training_eligible=False)
    fresh(EP/"session.json",meta)
    seal_raw(EP)
    fresh(EP/"mock_integrity.json",{p:sha(EP/p) for p in ["COMMITTED.json",*(x+".jsonl" for x in EXTRA)]})
    fresh(RAW/"plan.json",dict(kind=K,id=RUN,entries=[dict(split="train",path=str(EP))],
          auxiliary_sha256=sha(EP/"mock_integrity.json"),training_eligible=False,**LOCK))
    quality=evaluate_feedback(log["sensors"],sync["controller"],FPS,n)
    check(quality["uniform_usable"],"MOCK_FRESHNESS")
    result=dict(**FLAGS,id=ID+".6",run=RUN,task=TASK,episode=EP.name,frames=n,fps=FPS,
          markers=marks,phase_names=PHASES,events=obj.contact,ball_final=obj.mode,
          unconfirmed=sum(t["ack"]=="UNCONFIRMED" for t in log["targets"]),
          full_mock_writes=sink.next,geometry_samples=count,offline_geometry_ms_p50_p95=np.percentile(geometry_ms,[50,95]).tolist(),
          fk_abs_max_m=max_fk,elapsed_s=time.monotonic()-started,
          scene=report(),quality=quality,plan_sha256=sha(RAW/"plan.json"))
    fresh(OUT/"demo.json",result)
    print("SEALED",n,obj.contact,count,result["elapsed_s"],flush=True)


if __name__=="__main__":
    run()
