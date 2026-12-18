"""Unloaded lift with identical commanded hold, endpoint and minimum recorded duration."""
import json
from pathlib import Path
import sys
import rclpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'recovery002'))
from physical import FlatTrial
from verify_sim import log
from control_msgs.msg import JointTrajectoryControllerState
from rclpy.qos import qos_profile_sensor_data
from capture_sim import stamp_ns


class Empty(FlatTrial):
    def __init__(self,node,out):
        super().__init__(node,{'empty_control':True},'settle',out,True)
        self.ref=None
        self.subscription=node.create_subscription(JointTrajectoryControllerState,
            '/gripper_controller/controller_state',self.reference,qos_profile_sensor_data)

    def reference(self,msg):
        point=msg.reference if hasattr(msg,'reference') else msg.desired
        if point.positions:
            self.ref=point.positions[0]
            log(event='j6_reference',phase=self.phase,t=stamp_ns(msg.header.stamp),q=self.ref)

    def execute(self,goals):
        self.check_simulation()
        self.phase='align'
        self.move(0,goals['approach']['q'][:5])
        self.move(1,[goals['close']['q'][-1]])
        self.dwell(1.12)
        hold=goals['close']['q'][-1]
        if self.ref is None or abs(self.ref-hold)>.0002:
            raise RuntimeError('unloaded reference does not match loaded command')
        self.phase='lift'
        log(event='replay_lift',original_goal=goals['lift'],hold_rad=hold,actual_start=self.current()[1])
        self.move(0,goals['lift']['q'][:5],goals['lift']['duration'])
        self.dwell(.5)
        log(event='empty_pass',hold_rad=hold,observed_reference_rad=self.ref,q=self.current()[1])


if __name__=='__main__':
    out=Path(sys.argv[1])
    rclpy.init()
    node=rclpy.create_node('vla_rec004_unloaded')
    trial=Empty(node,out)
    status=3
    try:
        trial.execute(json.loads((out/'replay.json').read_text())['goals'])
        status=0
    except (RuntimeError,ValueError,TimeoutError,KeyboardInterrupt) as exc:
        log(event='error',phase=trial.phase,reason=str(exc))
    finally:
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(status)
