"""仅观测启动期位置接口及安全反馈。"""
import json
import math
import sys
from pathlib import Path
import time

from gazebo_msgs.msg import LinkStates, ContactsState
from control_msgs.msg import JointTrajectoryControllerState
from controller_manager_msgs.srv import ListControllers, ListHardwareInterfaces
from rcl_interfaces.msg import Log
import rclpy
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import JointState

from sim_action import LIMITS, NAMES
from capture_sim import stamp_ns
from action_probe import ActionProbe


def log(event, **data):
    print(json.dumps(dict(event=event, **data), allow_nan=False),flush=True)


def observe(node,out,do_action):
    cfg = json.loads((out/'parameters.json').read_text()) if (out/'parameters.json').is_file() else None
    balls = {}
    contacts = set()
    clock = 0
    first = previous = None
    violation = None
    last = time.monotonic()
    status = {}
    native_prev = None
    native_base = None
    native_file = (out/"launch.log").open()
    activated = None
    probe = None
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
            elif activated and probe is None and max(abs(a-b) for a,b in zip(activated[1],q))>.001:
                violation = 'startup position drift exceeds 0.01 rad'
            previous = (t,q)
        last = time.monotonic()

    def state(msg):
        reference = msg.reference if hasattr(msg,'reference') else msg.desired
        log('jtc_reference',sim_ns=stamp_ns(msg.header.stamp),names=list(msg.joint_names),
            reference_rad=list(reference.positions))

    def links(msg):
        nonlocal violation
        for name,slot in cfg['slots'].items():
            entity=f'ball_{name}::sphere'
            if entity not in msg.name:
                continue
            index=msg.name.index(entity)
            p=msg.pose[index].position
            v=msg.twist[index].linear
            pos=[p.x,p.y,p.z]
            speed=math.hypot(v.x,v.y,v.z)
            balls[name]=(pos,speed)
            log('ball',clock_ns=clock,slot=name,pos=pos,speed=speed)
            if math.dist(pos,slot['center_m'])>.001 or clock>500_000_000 and speed>.002:
                violation='flat scene ball moved unexpectedly'

    def contact(name,msg):
        nonlocal violation
        for entry in msg.states:
            pair=[entry.collision1_name,entry.collision2_name]
            if any('roarm_m3::' in x for x in pair):
                log('unexpected_contact',clock_ns=clock,pair=pair)
                violation='arm contact with bench or ball'
            if name in ('left','right') and any(f'ball_{name}::' in x for x in pair) and any('workbench::' in x for x in pair):
                contacts.add(name)

    subscriptions = [
        node.create_subscription(Clock,'/clock',update_clock,qos_profile_sensor_data),
        node.create_subscription(Log,'/rosout',audit,100),
        node.create_subscription(JointState,'/joint_states',feedback,100),
        node.create_subscription(JointTrajectoryControllerState,'/gripper_controller/controller_state',state,qos_profile_sensor_data),
        node.create_subscription(JointTrajectoryControllerState,'/hand_controller/controller_state',state,qos_profile_sensor_data),
    ]
    if cfg:
        subscriptions.append(node.create_subscription(LinkStates,'/sim_world/link_states',links,qos_profile_sensor_data))
        for name in ('left','right','workbench'):
            subscriptions.append(node.create_subscription(ContactsState,f'/sim_world/{name}_contacts',
                lambda msg,slot=name:contact(slot,msg),qos_profile_sensor_data))
    deadline = time.monotonic()+(34 if do_action else 28)
    next_query = 0.
    while time.monotonic()<deadline:
        rclpy.spin_once(node,timeout_sec=.025)
        now = time.monotonic()
        for line in native_file.readlines():
            if 'NATIVE_SAMPLE ' not in line:
                continue
            t,*raw = line.split('NATIVE_SAMPLE ',1)[1].split()
            if len(raw)<15:
                continue
            t = float(t)
            qv = [float(x) for x in raw[:12]]
            q,v = qv[::2],qv[1::2]
            base = [float(x) for x in raw[12].split('=',1)[1].split(',')]
            quat = [float(x) for x in raw[13].split('=',1)[1].split(',')]
            if native_base is None:
                native_base=(base,quat)
                log('native_first',sim_s=t,q=q,v=v,base=base,quat=quat)
            diff = None
            if native_prev and t>native_prev[0]:
                diff=[(a-b)/(t-native_prev[0]) for a,b in zip(q,native_prev[1])]
            bad = (not all(math.isfinite(x) for x in q+v+base+quat) or
                   any(not a-.001<=p<=b+.001 for p,(a,b) in zip(q,LIMITS)) or
                   any(abs(x)>maximum+1e-6 for x,maximum in zip(v,limits)) or
                   diff and any(abs(x)>maximum+1e-6 for x,maximum in zip(diff,limits)) or
                   math.dist(base,native_base[0])>.0005 or
                   min(math.dist(quat,native_base[1]),math.dist(quat,[-x for x in native_base[1]]))>.0005)
            if bad:
                log('native_violation',sim_s=t,q=q,v=v,difference_rad_s=diff,base=base,quat=quat)
                violation = 'native velocity, position difference, or base guard'
                break
            native_prev=(t,q)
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
            log('guard_stop',clock_ns=clock,reason=violation or 'feedback stale',motion_stage=probe.stage if probe else None)
            if probe:
                probe.stop(node)
            return 3
        claims=status.get('list_hardware_interfaces',[])
        controllers=status.get('list_controllers',[])
        expected=[f'{j}/position' for j in NAMES]
        active={name for name,state,_ in controllers if state=='active'}
        valid=sorted(claims)==sorted(expected) and active=={'joint_state_broadcaster','hand_controller','gripper_controller'}
        if probe:
            if not valid:
                log('guard_stop',clock_ns=clock,reason='ownership changed during Action')
                probe.stop(node)
                return 3
            try:
                if probe.step(*previous):
                    return 0
            except RuntimeError as exc:
                log('guard_stop',clock_ns=clock,reason=str(exc))
                probe.stop(node)
                return 3
        elif not valid:
            activated=None
        elif activated is None and previous:
            activated=(previous[0],previous[1])
        elif activated and previous and native_prev and previous[0]-activated[0]>=5_000_000_000:
            log('startup_observation',clock_ns=clock,claimed_j6=True,goals_sent=0,
                observed_sim_s=(previous[0]-activated[0])/1e9,position_rad=previous[1])
            if cfg:
                if set(balls)!={'left','right'} or contacts!={'left','right'}:
                    log('flat_fail',reason='missing ball/contact positive observations')
                    return 3
                log('flat_stable',clock_ns=clock,balls=balls,table_contacts=sorted(contacts))
            if not do_action:
                return 0
            probe=ActionProbe(node,*previous,log)
    if probe:
        probe.stop(node)
    log('timeout',clock_ns=clock,goals_sent=0)
    return 4


if __name__=='__main__':
    rclpy.init()
    node=rclpy.create_node('recovery_startup_observer')
    try:
        result=observe(node,Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=="seed-action")
    finally:
        node.destroy_node()
        rclpy.shutdown()
    sys.exit(result)
