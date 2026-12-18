"""Reuse the accepted 20 mm preload; change only the first lift path."""
import json
import math
from pathlib import Path
import sys

import rclpy
from control_msgs.msg import JointTrajectoryControllerState
from rclpy.qos import qos_profile_sensor_data

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'recovery003'))
from pinch import Pinch, ContactGate
from geometry_candidates import ik
from verify_sim import log
from capture_sim import stamp_ns


class MicroStop(RuntimeError):
    pass


class Micro(Pinch):
    def __init__(self,node,cfg,slot,out,chosen):
        super().__init__(node,cfg,slot,out,True)
        self.geometry=chosen
        self.probed=False
        self.subscription=node.create_subscription(JointTrajectoryControllerState,
            '/gripper_controller/controller_state',self.reference,qos_profile_sensor_data)

    def reference(self,msg):
        point=msg.reference if hasattr(msg,'reference') else msg.desired
        if point.positions:
            log(event='j6_reference',phase=self.phase,t=stamp_ns(msg.header.stamp),q=point.positions[0])

    def move(self,controller,targets,minimum=0.):
        if self.phase!='lift' or self.probed:
            return super().move(controller,targets,minimum)
        self.probed=True
        setup=self.geometry
        yaw=self.params['slots'][self.slot]['grasp'][0]
        for mm in (.5,1,2,5,10):
            endpoint=ik(yaw,setup['radial_adjustment_m'],setup['height_adjustment_m']+(mm+(.3 if mm==10 else 0))/1000)
            log(event='micro_goal',mm=mm,t=self.current()[0])
            super().move(controller,endpoint,1.2)
            self.dwell(.28)
            now=self.current()[0]
            lift=self.xyz[self.slot][0][2]-self.anchor[self.slot][2]
            supported=self.support_ns is not None and now-self.support_ns<150_000_000
            bilateral=self.bilateral_last is not None and now-self.bilateral_last<120_000_000
            log(event='micro_result',mm=mm,t=now,ball_lift_m=lift,support_recent=supported,
                bilateral_recent=bilateral,ball_world=self.xyz[self.slot][0],relative=self.xyz['relative'][0])
            threshold=.010 if mm==10 else mm*.0009
            if lift<threshold or supported or not bilateral:
                raise MicroStop('ball did not complete unsupported transfer')


if __name__=='__main__':
    out,slot=Path(sys.argv[1]),sys.argv[2]
    cfg=json.loads((out/'parameters.json').read_text())
    chosen=json.loads((out/'candidate.json').read_text())
    assert cfg['radius_m']==.010 and chosen['close_rad']==.27464
    x,y,_=cfg['slots'][slot]['center_m']
    yaw=chosen['yaw_rad']+math.atan2(y,x)-math.atan2(.05,.274528687)
    radial,z=chosen['radial_adjustment_m'],chosen['height_adjustment_m']
    target=cfg['slots'][slot]
    target['grasp']=ik(yaw,radial,z)
    target['approach']=ik(yaw,radial,z+.035)
    target['lift']={str(mm):ik(yaw,radial,z+mm/1000) for mm in (10,30,50,105)}
    cfg['open_rad'],cfg['close_rad']=chosen['open_rad'],chosen['close_rad']
    log(event='diagnostic_config',config=cfg,candidate=chosen)
    rclpy.init()
    node=rclpy.create_node('vla_rec004_micro')
    trial=Micro(node,cfg,slot,out,chosen)
    status='INTERNAL_ERROR'
    try:
        status=trial.run(chosen['minimum_close_s'])
    except (ContactGate,MicroStop,RuntimeError,ValueError,TimeoutError,KeyboardInterrupt) as exc:
        status='TRANSFER_FAIL' if isinstance(exc,MicroStop) else 'SAFETY_STOP'
        log(event='error',phase=trial.phase,reason=str(exc))
    finally:
        log(event='result',status=status,max_lift_m=trial.max_lift,phase=trial.phase)
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(0 if status=='DIAGNOSTIC_PASS' else 3)
