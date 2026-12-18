"""独立仿真轨迹与只读接触/球心验收，目标来自固定诊断姿态。"""
from collections import Counter
import json
import math
from pathlib import Path
import sys
import time

from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from gazebo_msgs.msg import ContactsState
from gazebo_msgs.srv import GetEntityState
import rclpy
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectoryPoint

from capture_sim import NS, stamp_ns
from sim_action import LIMITS, NAMES, SimAction, VELOCITY, plan
from verify_sim import log


class Trial(SimAction):
    def __init__(self,node,params,slot):
        super().__init__(node)
        self.params, self.slot = params, slot
        self.phase = 'settle'
        self.failure = None
        self.counts = Counter()
        self.last_contact_count = {}
        self.both_ns = []
        self.peaks = [0.]*6
        self.pending = {}
        self.xyz = {}
        self.anchor = {}
        self.max_lift = 0.
        self.last_position = None
        self.min_z = float('inf')
        self.support_ns = None
        self.bilateral_last = None
        self.last_query = 0
        self.prev_feedback = None
        self.extra = [node.create_subscription(ContactsState,f'/sim_world/{role}_contacts',
                      lambda msg, key=role: self.contact(key,msg),qos_profile_sensor_data)
                      for role in ('left','right','workbench','stops')]
        self.joint_trace = node.create_subscription(JointState,'/joint_states',self.joints,20)

    def joints(self,msg):
        q = dict(zip(msg.name,msg.position))
        v = dict(zip(msg.name,msg.velocity))
        if not all(j in q and j in v for j in NAMES):
            self.failure = 'missing joint feedback'
            return
        t = stamp_ns(msg.header.stamp)
        q, v = [q[j] for j in NAMES], [v[j] for j in NAMES]
        if not all(math.isfinite(x) for x in q+v):
            log(event='nonfinite_joint',t=t,q=[str(x) for x in q],v=[str(x) for x in v])
            self.failure = 'NaN/Inf joint feedback'
            return
        if self.prev_feedback and t > self.prev_feedback[0]:
            dt = (t-self.prev_feedback[0])/NS
            if dt <= .1:
                measured = [(a-b)/dt for a,b in zip(q,self.prev_feedback[1])]
                self.peaks = [max(old,abs(a),abs(b)) for old,a,b in zip(self.peaks,measured,v)]
                if any(max(abs(a),abs(b)) > cap+1e-6 for a,b,cap in zip(measured,v,[1.]*5+[.6])):
                    self.failure = 'actual velocity exceeds URDF limit'
        self.prev_feedback = (t,q)
        log(event='joint',phase=self.phase,t=t,q=q,v=v)
        if any(not lo-.001 <= a <= hi+.001 for a,(lo,hi) in zip(q,LIMITS)):
            self.failure = 'actual joint position outside limits'

    def contact(self,slot,msg):
        roles = set()
        t = stamp_ns(msg.header.stamp)
        for state in msg.states:
            pair = [state.collision1_name,state.collision2_name]
            scopes = set(part for name in pair for part in name.split('::'))
            expected = f'ball_{slot}' if slot in ('left','right') else slot
            if expected not in scopes:
                continue
            roles.update(scopes)
            depth = max(state.depths,default=0.)
            log(event='contact',phase=self.phase,slot=slot,t=t,pair=pair,depth=depth,
                normals=[[n.x,n.y,n.z] for n in state.contact_normals],
                forces=[[w.force.x,w.force.y,w.force.z] for w in state.wrenches])
            if not math.isfinite(depth) or depth > .003:
                self.failure = 'contact depth exceeds 3 mm'
            if 'roarm_m3' in scopes:
                if scopes & {'workbench','stops'}:
                    self.failure = 'robot/workbench or stop collision'
                if slot in ('left','right') and (slot != self.slot or
                      self.phase in ('settle','align','approach') or not scopes & {'link5','gripper_link'}):
                    self.failure = 'unexpected robot/ball contact'
        counted = (self.phase,slot)
        if self.last_contact_count.get(counted) == t:
            return
        if roles:
            self.last_contact_count[counted] = t
        if 'workbench' in roles:
            self.counts[(self.phase,slot,'table')] += 1
        if 'stops' in roles:
            self.counts[(self.phase,slot,'stop')] += 1
        if slot == self.slot:
            if roles & {'stops','workbench'}:
                self.support_ns = t
            for role in ('link5','gripper_link'):
                if role in roles:
                    self.counts[(self.phase,slot,role)] += 1
            if {'link5','gripper_link'} <= roles:
                self.bilateral_last = t
                if self.phase == 'prehold':
                    self.both_ns.append(t)

    def query(self):
        if self.params.get("empty_control"):
            return
        t,_ = self.current()
        if t-self.last_query < 25_000_000 or self.pending:
            return
        self.last_query = t
        names = {'left':'world','right':'world'}
        if self.slot in names:
            names['relative'] = 'roarm_m3::link5'
        for key,reference in names.items():
            ball = self.slot if key == 'relative' else key
            req = GetEntityState.Request(name=f'ball_{ball}::sphere',reference_frame=reference)
            future = self.verify.entity.call_async(req)
            self.pending[key] = future
            future.add_done_callback(lambda result,k=key: self.sample(k,result))

    def sample(self,key,future):
        self.pending.pop(key)
        result = future.result()
        if result is None or not result.success:
            self.failure = f'entity state unavailable: {key}'
            return
        p, o = result.state.pose.position, result.state.pose.orientation
        v = result.state.twist.linear
        q = [p.x,p.y,p.z]
        orientation = [o.x,o.y,o.z,o.w]
        speed = math.hypot(v.x,v.y,v.z)
        t = stamp_ns(result.header.stamp)
        if not all(math.isfinite(x) for x in q+orientation+[speed]):
            self.failure = 'NaN/Inf entity feedback'
            return
        self.xyz[key] = (q,speed,t)
        log(event='ball',phase=self.phase,key=key,t=t,xyz=q,orientation=orientation,speed=speed)
        if key in self.anchor and key != self.slot and math.dist(q,self.anchor[key]) > .003:
            self.failure = 'non-target ball moved'
        if key == self.slot and key in self.anchor:
            lift = q[2]-self.anchor[key][2]
            self.max_lift = max(self.max_lift,lift)
            if self.phase == 'hold':
                self.min_z = min(self.min_z,lift)
            if self.phase == 'lift' and self.max_lift > .004 and lift < self.max_lift-.004:
                self.failure = 'ball dropped during lift'

    def tick_safe(self):
        rclpy.spin_once(self.node,timeout_sec=.02)
        self.current()
        if self.failure:
            raise RuntimeError(self.failure)
        self.query()
        t,_ = self.current()
        for key, (_,_,stamp) in self.xyz.items():
            if stamp and t-stamp > .25*NS:
                raise RuntimeError(f'stale entity feedback: {key}')

    def wait(self,test,timeout=15):
        deadline = time.monotonic()+timeout
        while not test():
            if time.monotonic()>deadline:
                raise TimeoutError('diagnostic wall timeout')
            self.tick_safe()
        self.tick_safe()

    def dwell(self,seconds):
        until = self.current()[0]+round(seconds*NS)
        self.wait(lambda:self.current()[0]>=until)

    def cancel(self,future):
        deadline = time.monotonic()+2
        def complete(task):
            while not task.done() and time.monotonic()<deadline:
                rclpy.spin_once(self.node,timeout_sec=.03)
            return task.result() if task.done() else None
        handle = complete(future)
        if not handle or not handle.accepted:
            log(event='cancel',confirmed=bool(handle),locked=True)
            return
        ack = complete(handle.cancel_goal_async())
        terminal = complete(handle.get_result_async())
        log(event='cancel',ack=bool(ack and ack.goals_canceling),
            terminal=None if terminal is None else terminal.status,
            confirmed=bool(terminal and terminal.status==GoalStatus.STATUS_CANCELED),locked=True)

    def move(self,controller,targets,minimum=0):
        if self.latched:
            raise RuntimeError('control locked')
        stamp,current = self.current()
        part = slice(0,5) if controller==0 else slice(5,6)
        desired = current.copy()
        desired[part] = targets
        desired,duration = plan(current,NAMES,desired,'rad','absolute')
        duration = max(minimum,duration)
        goal = FollowJointTrajectory.Goal()
        clock = goal.trajectory.header.stamp
        clock.sec,clock.nanosec = divmod(stamp+150_000_000,NS)
        goal.trajectory.joint_names = NAMES[part]
        for values,seconds in ((current[part],0),(desired[part],duration)):
            point = JointTrajectoryPoint(positions=values,velocities=[0.]*len(values))
            point.time_from_start.sec,point.time_from_start.nanosec = divmod(round(seconds*NS),NS)
            goal.trajectory.points.append(point)
        log(event='goal',phase=self.phase,controller=controller,stamp=stamp,duration=duration,q=desired)
        f = self.clients[controller].send_goal_async(goal)
        try:
            self.wait(f.done,3)
            handle = f.result()
            if not handle.accepted:
                raise RuntimeError('trajectory rejected')
            result = handle.get_result_async()
            self.wait(result.done,max(12,duration*6))
            reply = result.result()
            if reply.status!=GoalStatus.STATUS_SUCCEEDED or reply.result.error_code:
                raise RuntimeError(f'trajectory failed: {reply.status} / {reply.result.error_code}')
            actual = self.current()[1][part]
            log(event='goal_result',phase=self.phase,q=actual)
            if max(abs(a-b) for a,b in zip(actual,desired[part]))>.02:
                raise RuntimeError('trajectory feedback target error')
        except (RuntimeError,ValueError,TimeoutError,KeyboardInterrupt):
            self.latched = True
            self.cancel(f)
            raise

    def run(self,period):
        self.check_simulation()
        self.dwell(1.)
        if self.params.get("empty_control"):
            return "SETTLE_PASS"
        for slot in ('left','right'):
            q,speed,_ = self.xyz[slot]
            cfg = self.params['slots'][slot]
            if (math.dist(q,cfg['center_m'])>.001 or speed>.002
                or self.counts[(self.phase,slot,'table')]<10 or self.counts[(self.phase,slot,'stop')]):
                raise RuntimeError(f'settle validation failed: {slot} {q} {speed}')
            self.anchor[slot] = q
        log(event='settled',xyz=self.anchor,spacing_m=math.dist(*self.anchor.values()))
        if self.slot == 'settle':
            return 'SETTLE_PASS'
        cfg = self.params['slots'][self.slot]
        self.phase = 'align'
        self.move(1,[self.params['open_rad']])
        self.move(0,cfg['approach'])
        self.phase = 'approach'
        self.move(0,cfg['grasp'])
        self.phase = 'close'
        self.move(1,[self.params['close_rad']],period)
        self.phase = 'prehold'
        self.dwell(.65)
        shift = math.dist(self.anchor[self.slot],self.xyz[self.slot][0])
        span = (self.both_ns[-1]-self.both_ns[0])/NS if self.both_ns else 0.
        longest = 0
        start = None
        previous = None
        for t in self.both_ns:
            if previous is None or t-previous > .035*NS:
                start = t
            longest = max(longest,t-start)
            previous = t
        log(event='prehold',both_frames=len(self.both_ns),span_s=span,continuous_s=longest/NS,shift_m=shift)
        if longest < .4*NS or shift > .004:
            return 'CONTACT_FAIL'
        if self.counts[('prehold',self.slot,'stop')]:
            return 'STOP_SUPPORT_FAIL'
        self.phase = 'lift'
        for mm in (10,30,50,105):
            self.move(0,cfg['lift'][str(mm)])
            self.dwell(.12)
            lift = self.xyz[self.slot][0][2]-self.anchor[self.slot][2]
            log(event='lift_step',commanded_mm=mm,actual_m=lift)
            if lift < {10:.006,30:.023,50:.043,105:.100}[mm]:
                return 'LIFT_FAIL'
        self.phase = 'hold'
        start = self.current()[0]
        relative = self.xyz['relative'][0]
        while self.current()[0]-start<3*NS:
            self.tick_safe()
            now = self.current()[0]
            if (self.min_z<.1 or math.dist(relative,self.xyz['relative'][0])>.003
                or self.support_ns and now-self.support_ns < .12*NS
                or not self.bilateral_last or now-self.bilateral_last > .12*NS):
                log(event='hold_fail',continuous_s=(now-start)/NS)
                return 'HOLD_FAIL'
        log(event='hold_pass',continuous_s=(self.current()[0]-start)/NS,min_m=self.min_z)
        self.phase = 'release'
        z = self.xyz[self.slot][0][2]
        self.move(1,[self.params['open_rad']])
        self.dwell(1.)
        landed,speed,_ = self.xyz[self.slot]
        log(event='release',before_z=z,landed=landed,speed=speed)
        if z-landed[2]<.09 or abs(landed[2]-self.anchor[self.slot][2])>.004 or speed>.01:
            return 'RELEASE_FAIL'
        return 'DIAGNOSTIC_PASS'


if __name__ == '__main__':
    path,slot,period = Path(sys.argv[1]),sys.argv[2],float(sys.argv[3])
    params = json.loads((path/'parameters.json').read_text())
    assert slot in ('settle','left','right')
    rclpy.init()
    node = rclpy.create_node('demo_phase02_trial')
    trial = Trial(node,params,slot)
    start = time.monotonic()
    status = "INTERNAL_ERROR"
    try:
        status = trial.run(period)
    except (RuntimeError,ValueError,TimeoutError,KeyboardInterrupt) as exc:
        status = 'SAFETY_STOP'
        log(event='error',reason=str(exc),phase=trial.phase)
    finally:
        log(event='result',tag='DIAGNOSTIC_ONLY',status=status,phase=trial.phase,
            max_lift_m=trial.max_lift,peak_rad_s=trial.peaks,
            counts={'/'.join(k):v for k,v in trial.counts.items()},
            sim_s=trial.feedback[-1][0]/NS if trial.feedback else None,wall_s=time.monotonic()-start)
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(0 if status in ('SETTLE_PASS','DIAGNOSTIC_PASS') else 3)
