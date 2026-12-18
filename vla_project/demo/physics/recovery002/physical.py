"""适配项目自有 JTC 类型，复用已有无附着物理夹持诊断。"""
import json
import math
from pathlib import Path
import sys

from controller_manager_msgs.srv import ListControllers, ListHardwareInterfaces
import rclpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from trial import Trial
from geometry import vertical
from sim_action import NAMES, LIMITS
from verify_sim import log


class FlatTrial(Trial):
    def __init__(self,node,cfg,slot,out,retime):
        super().__init__(node,cfg,slot)
        self.retime=retime
        self.native=(out/'launch.log').open()
        # 前一观察器已验证此前所有原生采样。
        self.native.seek(0,2)
        self.native_previous=None

    def check_simulation(self):
        base=self.verify.pose('base_link')
        log(event='base',xyz=[base.position.x,base.position.y,base.position.z])
        client=self.node.create_client(ListControllers,'/controller_manager/list_controllers')
        rows=self.verify.call(client,ListControllers.Request()).controller
        active={r.name:r.type for r in rows if r.state=='active'}
        expected={name:'vla_startup_seed/SeededJTC' for name in ('hand_controller','gripper_controller')}
        expected['joint_state_broadcaster']='joint_state_broadcaster/JointStateBroadcaster'
        if active!=expected:
            raise RuntimeError(f'wrong active controller set: {active}')
        interfaces=self.node.create_client(ListHardwareInterfaces,'/controller_manager/list_hardware_interfaces')
        state=self.verify.call(interfaces,ListHardwareInterfaces.Request())
        if {i.name for i in state.command_interfaces if i.is_claimed}!={j+'/position' for j in NAMES}:
            raise RuntimeError('wrong interface ownership')
        self.verify.tick(lambda: bool(self.feedback))
        if not all(c.wait_for_server(timeout_sec=3) for c in self.clients):
            raise RuntimeError('missing FollowJointTrajectory server')

    def move(self,controller,targets,minimum=0.):
        if self.retime:
            current=self.current()[1]
            part=slice(0,5) if controller==0 else slice(5,6)
            caps=[1.]*5+[.6]
            # 100 Hz 插值经 1 ms 物理步写入，按单步位置差分预留 20% 裕量。
            bound=max(1.65*10*abs(a-b)/(.8*cap)
                      for a,b,cap in zip(current[part],targets,caps[part]))
            minimum=max(minimum,bound)
            log(event='retime',phase=self.phase,controller=controller,minimum_s=minimum)
        return super().move(controller,targets,minimum)

    def tick_safe(self):
        super().tick_safe()
        for line in self.native.readlines():
            if 'NATIVE_SAMPLE ' not in line:
                continue
            t,*values=line.split('NATIVE_SAMPLE ',1)[1].split()
            if len(values)<15:
                continue
            time=float(t)
            qv=list(map(float,values[:12]))
            q,v=qv[::2],qv[1::2]
            limits=[1.]*5+[.6]
            diff=None
            if self.native_previous and time>self.native_previous[0]:
                dt=time-self.native_previous[0]
                diff=[(a-b)/dt for a,b in zip(q,self.native_previous[1])]
            self.native_previous=(time,q)
            if (not all(math.isfinite(x) for x in qv)
                or any(not lo-.001<=a<=hi+.001 for a,(lo,hi) in zip(q,LIMITS))
                or any(abs(a)>limit+1e-6 for a,limit in zip(v,limits))
                or diff and any(abs(a)>limit+1e-6 for a,limit in zip(diff,limits))):
                log(event='native_motion_violation',phase=self.phase,t=time,q=q,v=v,diff=diff)
                raise RuntimeError('native motion guard stopped trial')


if __name__=='__main__':
    out=Path(sys.argv[1])
    slot=sys.argv[2]
    cfg=json.loads((out/'parameters.json').read_text())
    rclpy.init()
    node=rclpy.create_node('flat_grasp_diagnostic')
    variant=sys.argv[3] if len(sys.argv)>3 else ''
    if variant=='high' and cfg['radius_m']<.015:
        spec=cfg['slots'][slot]
        r=cfg['radius_m']
        # 用上一阶段原始 STL 两面接触角筛查的候选位置与闭口值。
        spec['grasp'][0]=math.atan2(spec['center_m'][1],spec['center_m'][0])-math.atan2(.010025-r,.279)
        for mm in ('10','30','50','105'):
            spec['lift'][mm]=vertical(spec['grasp'],int(mm)/1000)
        cfg['close_rad']=.362 if r==.012 else .287
        log(event='diameter_geometry',diameter_mm=2000*r,close_rad=cfg['close_rad'],grasp=spec['grasp'])
    if variant=='high':
        # 原预接近阶段低于球顶。先在场景上方对齐，再沿受限 IK 路径下探。
        cfg['slots'][slot]['approach']=vertical(cfg['slots'][slot]['grasp'],.035)
        log(event='approach_variant',clearance_offset_m=.035,slot=slot,angles=cfg['slots'][slot]['approach'])
    trial=FlatTrial(node,cfg,slot,out,variant in ('retime','high'))
    status='INTERNAL_ERROR'
    try:
        status=trial.run(0.)
    except (RuntimeError,TimeoutError,ValueError) as exc:
        status='SAFETY_STOP'
        log(event='error',phase=trial.phase,reason=str(exc))
    finally:
        log(event='result',tag='DIAGNOSTIC_ONLY',status=status,phase=trial.phase,max_lift_m=trial.max_lift,
            peak_rad_s=trial.peaks,counts={'/'.join(k):v for k,v in trial.counts.items()})
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(0 if status=='DIAGNOSTIC_PASS' else 3)
