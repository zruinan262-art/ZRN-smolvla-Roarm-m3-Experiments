"""无机械臂、无 Action 的双球工作台正对照。"""
from collections import Counter
import json
import math
from pathlib import Path
import sys

from gazebo_msgs.msg import ContactsState, LinkStates
from rosgraph_msgs.msg import Clock
import rclpy
from rclpy.qos import qos_profile_sensor_data

from capture_sim import NS, stamp_ns
from verify_sim import Verify, log


def check(directory,node):
    cfg = json.loads((directory/'parameters.json').read_text())
    rolling = cfg.get('rolling_pulse',False)
    counts = Counter()
    peaks = Counter()
    seen = set()

    def contact(slot,msg):
        stamp = stamp_ns(msg.header.stamp)
        for state in msg.states:
            pair = (state.collision1_name,state.collision2_name)
            scopes = {part for name in pair for part in name.split('::')}
            if f'ball_{slot}' not in scopes or (slot,stamp,pair) in seen:
                continue
            depth = max(state.depths,default=0.)
            seen.add((slot,stamp,pair))
            peaks[slot] = max(peaks[slot],depth)
            counts[slot,'table' if 'workbench' in scopes else 'unexpected'] += 1
            log(event='contact',slot=slot,t=stamp,pair=pair,depth_m=depth)

    subscriptions = [node.create_subscription(ContactsState,f'/sim_world/{slot}_contacts',
                     lambda msg,key=slot: contact(key,msg),qos_profile_sensor_data) for slot in ('left','right')]
    verify = Verify(node)
    stamps = 0
    traces = {name:[] for name in cfg['slots']}

    def clock(message):
        nonlocal stamps
        stamps = stamp_ns(message.clock)

    def states(message):
        for name,rows in traces.items():
            link = f'ball_{name}::sphere'
            if not stamps or link not in message.name or rows and rows[-1][0] == stamps:
                continue
            index = message.name.index(link)
            p = message.pose[index].position
            v = message.twist[index].linear
            point, speed = [p.x,p.y,p.z],math.hypot(v.x,v.y,v.z)
            w = message.twist[index].angular
            spin = math.hypot(w.x,w.y,w.z)
            log(event='ball',slot=name,t=stamps,xyz=point,speed_m_s=speed,angular_rad_s=spin)
            rows.append((stamps,point,speed,spin))

    subscriptions.append(node.create_subscription(Clock,'/clock',clock,qos_profile_sensor_data))
    subscriptions.append(node.create_subscription(LinkStates,'/sim_world/link_states',states,qos_profile_sensor_data))
    verify.tick(lambda:all(len(rows)>1 and (rows[-1][0]>=1.85*NS if rolling else rows[-1][0]-rows[0][0]>=NS) for rows in traces.values()),seconds=15)
    samples = {}
    for name,slot in cfg['slots'].items():
        rows = traces[name]
        baseline = [r for r in rows[2:] if not rolling or r[0]<1.4*NS]
        if (not baseline or max(math.dist(row[1],slot['center_m']) for row in baseline)>.001
            or max(row[2] for row in baseline[-5:])>.002
            or counts[name,'table']<10 or counts[name,'unexpected'] or peaks[name]>.001):
            raise RuntimeError(f'bench settle failed: {name}')
        samples[name] = rows[-1][1]
    if rolling:
        dx = samples['left'][0]-cfg['slots']['left']['center_m'][0]
        spin = max(r[3] for r in traces['left'])
        if not .005<dx<.12 or spin<.1 or math.dist(samples['right'],cfg['slots']['right']['center_m'])>.001:
            raise RuntimeError(f'rolling probe failed: dx={dx}, spin={spin}')
        log(event='rolling',dx_m=dx,max_spin_rad_s=spin,force_N=.03,duration_s=.05)
    log(event='result',tag='DIAGNOSTIC_ONLY',status='ROLL_PASS' if rolling else 'BENCH_ONLY_PASS',xyz=samples,
        spacing_m=math.dist(*samples.values()),depth_m=dict(peaks),
        table_frames={key:counts[key,'table'] for key in samples},subscribers=len(subscriptions))


if __name__ == '__main__':
    rclpy.init()
    node = rclpy.create_node('demo_bench_probe')
    try:
        check(Path(sys.argv[1]),node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
