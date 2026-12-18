"""在启动验收后通过现有 JTC Action 验证低幅轨迹及取消。"""
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient
from trajectory_msgs.msg import JointTrajectoryPoint


class ActionProbe:
    def __init__(self,node,stamp,q,log):
        self.log=log
        self.client=ActionClient(node,FollowJointTrajectory,'/gripper_controller/follow_joint_trajectory')
        self.stage='wait_server'
        self.goal=None
        self.result=None
        self.ack=None
        self.start=stamp
        self.hand=q[:5]

    def send(self,t,q,delta,duration):
        goal=FollowJointTrajectory.Goal()
        goal.trajectory.joint_names=['link5_to_gripper_link']
        current=q[-1]
        self.target=current+delta if current+delta<1.49 else current-delta
        if not 0<=self.target<=1.5:
            raise RuntimeError('target outside J6 bounds')
        header=goal.trajectory.header.stamp
        planned=t+150_000_000
        header.sec,header.nanosec=divmod(planned,1_000_000_000)
        for q,seconds in [(current,0),(self.target,duration)]:
            point=JointTrajectoryPoint(positions=[q],velocities=[0.])
            point.time_from_start.sec,point.time_from_start.nanosec=divmod(round(seconds*1e9),1_000_000_000)
            goal.trajectory.points.append(point)
        self.log('goal',sim_ns=t,start_ns=planned,target_rad=self.target,duration_s=duration,stage=self.stage)
        self.pending=self.client.send_goal_async(goal)
        self.start=planned
        self.goal=self.result=None

    def stop(self,node):
        import rclpy
        import time
        if self.stage in ('wait_server','post_cancel'):
            return
        until=time.monotonic()+2.
        if self.goal is None and hasattr(self,'pending'):
            while not self.pending.done() and time.monotonic()<until:
                rclpy.spin_once(node,timeout_sec=.03)
            if self.pending.done():
                self.goal=self.pending.result()
        if not self.goal or not self.goal.accepted:
            self.log('guard_cancel',confirmed=False)
            return
        cancel=self.goal.cancel_goal_async()
        terminal=self.goal.get_result_async()
        while not (cancel.done() and terminal.done()) and time.monotonic()<until:
            rclpy.spin_once(node,timeout_sec=.03)
        self.log('guard_cancel',confirmed=terminal.done() and terminal.result().status==GoalStatus.STATUS_CANCELED)

    def step(self,t,q):
        if max(abs(a-b) for a,b in zip(q[:5],self.hand))>.001:
            raise RuntimeError('non-J6 joint drift during action')
        if self.stage=='wait_server':
            if self.client.server_is_ready():
                self.stage='completion'
                self.send(t,q,.015,1.2)
            return False
        if self.stage=='post_cancel':
            if abs(q[-1]-self.cancel_q)>.001:
                raise RuntimeError('old goal continued after cancel')
            if t-self.start>=800_000_000:
                self.log('action_pass',sim_ns=t,position_rad=q[-1],cancel_target_rad=self.target)
                return True
            return False
        if self.goal is None and self.pending.done():
            self.goal=self.pending.result()
            if not self.goal.accepted:
                raise RuntimeError('J6 goal rejected')
            self.result=self.goal.get_result_async()
        if self.stage=='completion' and self.result and self.result.done():
            reply=self.result.result()
            error=abs(q[-1]-self.target)
            self.log('goal_result',sim_ns=t,status=reply.status,error_code=reply.result.error_code,
                     error_rad=error,position_rad=q[-1])
            if reply.status!=GoalStatus.STATUS_SUCCEEDED or reply.result.error_code or error>.002:
                raise RuntimeError('J6 completion failed')
            self.stage='cancel_motion'
            self.send(t,q,.025,3.)
        if self.stage=='cancel_motion' and self.goal and self.ack is None and t-self.start>=500_000_000:
            self.log('cancel_request',sim_ns=t,position_rad=q[-1])
            self.ack=self.goal.cancel_goal_async()
        if self.stage=='cancel_motion' and self.ack and self.ack.done() and self.result.done():
            reply=self.result.result()
            accepted=bool(self.ack.result().goals_canceling)
            self.log('cancel_result',sim_ns=t,accepted=accepted,status=reply.status,position_rad=q[-1])
            if not accepted or reply.status!=GoalStatus.STATUS_CANCELED or abs(q[-1]-self.target)<.005:
                raise RuntimeError('J6 cancellation failed')
            self.stage='post_cancel'
            self.cancel_q=q[-1]
            self.start=t
        return False
