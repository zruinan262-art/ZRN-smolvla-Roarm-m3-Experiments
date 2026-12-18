"""仅观测启动期位置接口及安全反馈。"""
import json
import math
import sys
import time

from control_msgs.msg import JointTrajectoryControllerState
from controller_manager_msgs.srv import ListControllers, ListHardwareInterfaces
from rcl_interfaces.msg import Log
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState

from sim_action import LIMITS, NAMES
from capture_sim import stamp_ns


def log(event, **data):
    print(json.dumps(dict(event=event, **data), allow_nan=False),flush=True)


def observe(node):
    clock = 0
    first = previous = None
    violation = None
    last = time.monotonic()
    status = {}
    requests = {}
    clients = {name:node.create_client(kind, f'/controller_manager/{name}') for name,kind in (
        ('list_controllers',ListControllers),('list_hardware_interfaces',ListHardwareInterfaces))}
    limits = (1.,1.,1.,1.,1.,.6)

    def update_clock(msg):
        nonlocal clock
        clock = stamp_ns(msg.clock)

    def audit(msg):
        text = msg.msg
        if any(word in text.lower() for word in ('initializ','loading','activat','controller_manager','gazebo')):
            log('rosout',clock_ns=clock,name=msg.name,message=text)

    def feedback(msg):
        nonlocal first,previous,violation,last
        q = dict(zip(msg.name,msg.position))
        v = dict(zip(msg.name,msg.velocity))
        if not all(j in q and j in v for j in NAMES):
            violation = 'joint feedback fields incomplete'
            return
        t = stamp_ns(msg.header.stamp)
        q,v = [q[j] for j in NAMES],[v[j] for j in NAMES]
        finite = all(math.isfinite(x) for x in q+v)
        diff = None
        if finite and previous and t>previous[0]:
            diff = [(a-b)*1e9/(t-previous[0]) for a,b in zip(q,previous[1])]
        log('joint',sim_ns=t,q=[str(x) for x in q] if not finite else q,
            v=[str(x) for x in v] if not finite else v,difference_rad_s=diff)
        if not finite:
            violation = 'NaN/Inf'
        elif any(not a-.001<=p<=b+.001 for p,(a,b) in zip(q,LIMITS)):
            violation = 'joint position outside limits'
        elif any(abs(x)>maximum+1e-6 for x,maximum in zip(v,limits)):
            violation = 'native velocity in JointState exceeds limit'
        elif diff and any(abs(x)>maximum+1e-6 for x,maximum in zip(diff,limits)):
            violation = 'position-difference speed exceeds limit'
        if finite:
            if first is None:
                first = (t,q)
            elif max(abs(a-b) for a,b in zip(first[1],q))>.01:
                violation = 'startup position drift exceeds 0.01 rad'
            previous = (t,q)
        last = time.monotonic()

    def state(msg):
        reference = getattr(msg,'reference',msg.desired)
        log('jtc_reference',sim_ns=stamp_ns(msg.header.stamp),names=list(msg.joint_names),
            reference_rad=list(reference.positions))

    subscriptions = [
        node.create_subscription(Clock,'/clock',update_clock,qos_profile_sensor_data),
        node.create_subscription(Log,'/rosout',audit,100),
        node.create_subscription(JointState,'/joint_states',feedback,100),
        node.create_subscription(JointTrajectoryControllerState,'/gripper_controller/controller_state',state,10),
    ]
    deadline = time.monotonic()+20
    next_query = 0.
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.025)
        now = time.monotonic()
        if now>=next_query:
            next_query = now+.15
            for key,client in clients.items():
                if key not in requests and client.service_is_ready():
                    requests[key] = client.call_async(client.srv_type.Request())
        for key,future in list(requests.items()):
            if not future.done():
                continue
            response = future.result()
            requests.pop(key)
            result = ([(x.name,x.state,x.type) for x in response.controller] if key=='list_controllers'
                      else [x.name for x in response.command_interfaces if x.is_claimed])
            if status.get(key)!=result:
                status[key]=result
                log(key,clock_ns=clock,result=result)
        if violation or first and now-last>1.:
            log('guard_stop',clock_ns=clock,reason=violation or 'feedback stale',goals_sent=0)
            return 3
        if first and previous and previous[0]-first[0]>=5_000_000_000:
            j6='link5_to_gripper_link/position'
            valid=status.get('list_hardware_interfaces',[]).count(j6)==1
            log('startup_observation',clock_ns=clock,claimed_j6=valid,goals_sent=0)
            return 0 if valid else 4
    log('timeout',clock_ns=clock,goals_sent=0)
    return 4


if __name__=='__main__':
    rclpy.init()
    node=rclpy.create_node('recovery_startup_observer')
    try:
        result=observe(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(result)
