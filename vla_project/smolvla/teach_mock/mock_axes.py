"""只在内存中计算虚拟关节。无设备字节序列、传输地址或真实设备类。"""
from __future__ import annotations

from m2 import K, MS, NS, FLAGS, check
from math import pi, floor, copysign, isfinite, exp
from protocol import decode_tx, TX, physical

U=2*pi/4096
# 由 URDF 批量筛查的虚构场景起点，单位是反馈域一圈 4096 格的格数。
START=(-161,247,1189,60,-27,468)
OFFSET=(1,-1,0,-1,1,0)
GEAR={"fine":1, "slow":2, "low":3}


def rad(ticks):
    return [v*U for v in ticks]


def wire(state):
    return [*state[:5],pi-state[5]]


def firmware_counts(joint_input):
    """复现示例中浮点舍入和中心偏置。任何越界或内部限幅都拒绝，避免隐式饱和。"""
    check(len(joint_input)==6 and all(type(x) in (float,int) and isfinite(x) for x in joint_input),
          "NONFINITE_TARGET")
    b,s,e,w,r,g=joint_input
    check(abs(b)<=pi and abs(s)<=pi/2 and abs(w)<=pi/2 and abs(r)<=pi, "JOINT_LIMIT")
    def rounded(v):
        return int(copysign(floor(abs(v)/(2*pi)*4096+.5),v))
    b,s,e,w,r,g=map(rounded,(b,s,e,w,r,g))
    counts=[2047-b,2047+s,2047-s,1024+e,2047+w,2047-r,g]
    check(all(0<=x<=4095 for x in counts) and 1024<=counts[3]<=3071 and 700<=g<=3396,"POST_LIMIT_RANGE")
    return counts


def candidate(ticks):
    """名义值维持独立累加器。只对模型的写入域做一次中心换算，避免每周期积累 1 格。"""
    check(len(ticks)==6 and all(type(x) is int for x in ticks),"TICK_DOMAIN")
    q=rad(ticks)
    command=wire(rad([t-z for t,z in zip(ticks,OFFSET)]))
    counts=firmware_counts(command)
    b,s,mirror,e,w,r,g=counts
    check(s+mirror==4094 and [2048-b,s-2048,e-1024,w-2048,2048-r,2048-g]==list(ticks),
          "QUANTIZATION_MISMATCH")
    return dict(canonical_rad=q,wire_model_rad=command,counts=counts)


def advance(ticks,axis,sign,gear,fps):
    check(type(axis) is int and 1<=axis<=6 and type(sign) is int and sign in (-1,1)
          and gear in GEAR and fps in (10,20),"INTENT_RANGE")
    new=list(ticks)
    new[axis-1]+=sign*GEAR[gear]*(20//fps)
    return new


def response(actual,previous,elapsed):
    """一阶滞后模拟器，时间常数仅供合成演示。输入是前周期虚拟回执，不按本帧目标伪造反馈。"""
    ratio=1-exp(-elapsed/.105)
    return [x+ratio*(y-x) for x,y in zip(actual,previous)]


def evaluate(scene,previous,ticks,feedback,fps,alarm=False,fresh_axes=(True,)*6):
    check(alarm is False,"ALARM")
    check(tuple(fresh_axes)==(True,)*6 and all(type(x) is bool for x in fresh_axes),"STALE_AXIS")
    q=candidate(ticks)
    review=scene.path(rad(previous),q["canonical_rad"],1/fps,feedback)
    return dict(**q,**review,verdict="MOCK_ONLY",clipped=False)


class MemorySink:
    """模拟写入单独编号。真实发送与真实回执字段始终为空。没有后端选择或解锁选项。"""
    def __init__(self):
        self.next=0

    def commit(self,approved,seq,at_ns,ack_delay=None):
        check(type(seq) is int and seq==self.next and type(at_ns) is int,"MOCK_ORDER")
        check(approved.get("verdict")=="MOCK_ONLY" and approved.get("moveit")=="SAMPLED_CLEAR_DIAGNOSTIC"
              and approved.get("real_motion_approved") is False and approved.get("clipped") is False,"NO_REVIEW")
        counts=firmware_counts(approved["wire_model_rad"])
        b,s,mirror,e,w,r,g=counts
        target=rad([2048-b,s-2048,e-1024,w-2048,2048-r,2048-g])
        check(counts==approved["counts"] and target==approved["canonical_rad"] and s+mirror==4094,
              "TARGET_CHANGED")
        acked=ack_delay is not None
        receipt=dict(kind=K,seq=seq,transport="MEMORY_ONLY",mock_write_ns=at_ns,real_tx=None,
                     sent_counts=counts.copy(),mock_target_rad=approved["canonical_rad"].copy(),real_ack=None,
                     mock_ack="CONFIRMED" if acked else "UNCONFIRMED",
                     mock_ack_ns=at_ns+ack_delay if acked else None)
        self.next+=1
        return receipt
