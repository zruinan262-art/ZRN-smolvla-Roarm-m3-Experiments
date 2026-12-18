"""执行静态筛选后的独立夹持诊断并保留真实碰撞点。"""
import json
import math
from pathlib import Path
import sys

import rclpy

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'recovery002'))
from physical import FlatTrial
from geometry_candidates import ik
from geometry import vertical
from capture_sim import NS,stamp_ns
from verify_sim import log


class ContactGate(RuntimeError):
    """未达到台面预夹持进入抬升的实验门槛。"""


class Pinch(FlatTrial):
    def move(self,controller,targets,minimum=0.):
        if self.phase=='lift':
            minimum=max(minimum,self.params.get('minimum_lift_s',0.))
        return super().move(controller,targets,minimum)

    def contact(self,slot,msg):
        if slot==self.slot:
            for state in msg.states:
                pair=[state.collision1_name,state.collision2_name]
                if any(name.startswith('roarm_m3::') for name in pair):
                    log(event='jaw_points',phase=self.phase,slot=slot,t=stamp_ns(msg.header.stamp),
                        pair=pair,points=[[p.x,p.y,p.z] for p in state.contact_positions],
                        normals=[[n.x,n.y,n.z] for n in state.contact_normals],
                        depths=list(state.depths),wrenches=[[w.force.x,w.force.y,w.force.z] for w in state.wrenches])
        super().contact(slot,msg)

    def sample(self,key,future):
        answer=future.result()
        if key in (self.slot,'relative') and answer and answer.success:
            lin,ang=answer.state.twist.linear,answer.state.twist.angular
            velocity=[lin.x,lin.y,lin.z]
            omega=[ang.x,ang.y,ang.z]
            if all(math.isfinite(x) for x in velocity+omega):
                radius=self.params['radius_m']
                log(event='ball_twist',phase=self.phase,key=key,t=stamp_ns(answer.header.stamp),
                    linear=velocity,angular=omega,
                    table_tangent_m_s=math.hypot(lin.x-radius*ang.y,lin.y+radius*ang.x) if key==self.slot else None)
        super().sample(key,future)

    def dwell(self,seconds):
        if self.phase!='prehold':
            return super().dwell(seconds)
        start=self.current()[0]
        relative0=self.xyz['relative'][0]
        super().dwell(1.12)
        unique=sorted(set(t for t in self.both_ns if t>=start))
        streak=longest=0
        previous=None
        for t in unique:
            if previous is not None and t-previous<=.025*NS:
                streak+=t-previous
            else:
                streak=0
            longest=max(longest,streak)
            previous=t
        shift=math.dist(self.anchor[self.slot],self.xyz[self.slot][0])
        relative_shift=math.dist(relative0,self.xyz['relative'][0])
        log(event='prehold_gate',t=self.current()[0],both_frames=len(unique),
            first_s=unique[0]/NS if unique else None,last_s=unique[-1]/NS if unique else None,
            continuous_s=longest/NS,shift_m=shift,relative_shift_m=relative_shift)
        if longest < NS or relative_shift>.002 or shift>.004:
            raise ContactGate('requires one continuous second of bilateral prehold and bounded slip')


if __name__=='__main__':
    out,slot=Path(sys.argv[1]),sys.argv[2]
    cfg=json.loads((out/'parameters.json').read_text())
    chosen=json.loads((out/'candidate.json').read_text())
    target=cfg['slots'][slot]
    assert abs(cfg['radius_m']*2000-chosen['diameter_mm'])<1e-9
    if chosen.get('baseline'):
        target['approach']=vertical(target['grasp'],.035)
    else:
        x,y,_=target['center_m']
        yaw=chosen['yaw_rad']+math.atan2(y,x)-math.atan2(.05,.274528687)
        radial,offset=chosen['radial_adjustment_m'],chosen['height_adjustment_m']
        target['grasp']=ik(yaw,radial,offset)
        target['approach']=ik(yaw,radial,offset+.035)
        target['lift']={str(mm):ik(yaw,radial,offset+mm/1000) for mm in (10,30,50,105)}
    cfg['open_rad']=chosen['open_rad']
    cfg['close_rad']=chosen['close_rad']
    cfg['minimum_lift_s']=chosen.get('minimum_lift_s',0.)
    log(event='diagnostic_config',config=cfg,candidate=chosen)
    rclpy.init()
    node=rclpy.create_node('rec003_pinch')
    trial=Pinch(node,cfg,slot,out,True)
    status='INTERNAL_ERROR'
    try:
        status=trial.run(float(chosen.get('minimum_close_s',0)))
    except ContactGate as exc:
        status='CONTACT_FAIL'
        log(event='error',phase=trial.phase,reason=str(exc))
    except (RuntimeError,TimeoutError,ValueError,KeyboardInterrupt) as exc:
        status='SAFETY_STOP'
        log(event='error',phase=trial.phase,reason=str(exc))
    finally:
        log(event='result',tag='DIAGNOSTIC_ONLY',status=status,phase=trial.phase,
            max_lift_m=trial.max_lift,peak_rad_s=trial.peaks,
            counts={'/'.join(k):v for k,v in trial.counts.items()})
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(0 if status=='DIAGNOSTIC_PASS' else 3)
