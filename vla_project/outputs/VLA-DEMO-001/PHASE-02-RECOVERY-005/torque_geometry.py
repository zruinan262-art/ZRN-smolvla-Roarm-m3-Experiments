"""Offline signed J6 moment arms from historical Gazebo contact data."""
from bisect import bisect_left
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from geometry import JOINTS, link5_pose, values


def main(trial):
    sample = {}
    with (trial/'physical.jsonl').open() as trace:
        rows = [json.loads(line) for line in trace]
    joints={r['t']:r['q'] for r in rows if r.get('event')=='joint'}
    keys=sorted(joints)
    for r in rows:
        if r.get('event')!='jaw_points' or r['phase']!='prehold':
            continue
        if '::gripper_link::' not in r['pair'][0] or not r['pair'][1].startswith('ball_'):
            continue
        stamp=r['t']
        i=bisect_left(keys,stamp)
        t=min(keys[max(0,i-1):i+1],key=lambda x:abs(x-stamp))
        if abs(t-stamp)>10_000_000:
            continue
        q=joints[t]
        p,rot=link5_pose(q[:5])
        jo=JOINTS[-1].find('origin')
        origin=p+rot.apply(values(jo,'xyz'))
        zero=rot*Rotation.from_euler('xyz',values(jo,'rpy'))
        axis=zero.apply([0,0,1])
        moving=zero*Rotation.from_rotvec([0,0,q[-1]])
        moments=[]
        for point,n,f in zip(r['points'],r['normals'],r['wrenches'],strict=True):
            j=np.cross(axis,np.asarray(point)-origin)
            force=moving.apply(f)
            moments.append({'p_m':point,'axis_world':axis.tolist(),'origin_world_m':origin.tolist(),
                'normal_on_ball':(-np.array(n)).tolist(),'jacobian_m_per_rad':j.tolist(),
                'signed_normal_lever_m':float(j@(-np.array(n))),
                'force_on_jaw_world_N':force.tolist(),'reaction_tau_Nm':float(j@force)})
        if moments and stamp not in sample:
            sample[stamp]={'sample_ns':stamp,'joint_ns':t,'q6_rad':q[-1],'points':moments,
                           'reaction_sum_Nm':sum(p['reaction_tau_Nm'] for p in moments)}
    values_all=list(sample.values())
    levers=[p['signed_normal_lever_m'] for r in values_all for p in r['points']]
    torques=[r['reaction_sum_Nm'] for r in values_all]
    print(json.dumps({'source':str(trial),'samples':len(values_all),'normal_lever_m':[min(levers),median(levers),max(levers)],
        'signed_reaction_torque_Nm':[min(torques),median(torques),max(torques)],
        'representative':values_all[len(values_all)//2],
        'limitations':['finite time alignment with ROS2 state','duplicated contact reports select first',
                       'uses body1 wrench and closest message FK','free couple and dynamic compensation unavailable',
                       'diagnostic values only, not proposed command bounds']},indent=2))


if __name__=='__main__':
    main(Path(sys.argv[1]))
