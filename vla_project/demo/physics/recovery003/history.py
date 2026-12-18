"""以 ROS 消息自身的仿真时标重建已归档的接触与球体运动。"""
import bisect
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

NS=1_000_000_000


def analyze(path, slot):
    rows=[json.loads(line) for line in path.read_text().splitlines()]
    balls={r['t']:r for r in rows if r.get('event')=='ball' and r.get('key')==slot and r['t']}
    joints={r['t']:r for r in rows if r.get('event')=='joint'}
    contact={'fixed':{},'moving':{}}
    for row in rows:
        if row.get('event')!='contact' or row['slot']!=slot:
            continue
        roles={part for name in row['pair'] for part in name.split('::')}
        for side,link in [('fixed','link5'),('moving','gripper_link')]:
            if link in roles:
                contact[side].setdefault(row['t'],row)
    phases={r['phase'] for r in balls.values()}
    target_phase='close' if 'close' in phases else 'approach'
    active=sorted(r['t'] for r in balls.values() if r['phase']==target_phase)
    zero=np.array(balls[active[0]]['xyz'])
    joint_times=sorted(joints)
    ball_times=sorted(balls)

    def nearest(t,times,table):
        idx=bisect.bisect_left(times,t)
        choices=times[max(idx-1,0):idx+1]
        return table[min(choices,key=lambda x:abs(x-t))]

    records=[]
    for t in sorted(set(active)|set(contact['fixed'])|set(contact['moving'])):
        ball=nearest(t,ball_times,balls)
        q=nearest(t,joint_times,joints)
        records.append(dict(trial=path.parent.name,t=t,ball_time=ball['t'],joint_time=q['t'],
            phase=ball['phase'],xyz=ball['xyz'],displacement_m=(np.array(ball['xyz'])-zero).tolist(),
            j6_rad=q['q'][-1],contacts={key:table[t] for key,table in contact.items() if t in table}))
    first_displacement=next((r for r in records if math.hypot(*r['displacement_m'][:2])>=.0005),None)
    overlap=sorted(set(contact['fixed'])&set(contact['moving']))
    tail=balls[max(balls)]
    roll=[]
    for a,b in zip(active,active[1:]):
        first,last=balls[a],balls[b]
        if not 0<b-a<=150_000_000:
            continue
        dt=(b-a)/NS
        omega=(Rotation.from_quat(last['orientation'])*Rotation.from_quat(first['orientation']).inv()).as_rotvec()/dt
        vel=(np.array(last['xyz'])-first['xyz'])/dt
        radius=.012 if '24' in path.parent.name else .015
        slip=vel+np.cross(omega,[0,0,-radius])
        roll.append((b,float(np.linalg.norm(omega)),float(np.linalg.norm(slip[:2]))))
    return dict(trial=path.parent.name,first={k:next((r for r in records if k in r['contacts']),None) for k in contact},
                last_s={k:max(x,default=0)/NS for k,x in contact.items()},
                first_translation_over_0p5mm=first_displacement,bilateral_stamps_s=[t/NS for t in overlap],
                final_delta_m=(np.array(tail['xyz'])-zero).tolist(),
                maximum_angular_rad_s=max((r[1] for r in roll),default=0.),
                maximum_estimated_table_slip_m_s=max((r[2] for r in roll),default=0.),
                final_j6_rad=joints[max(joints)]['q'][-1],
                historical_contact_positions='not logged; normals and wrench available'),records


if __name__=='__main__':
    prior,out=map(Path,sys.argv[1:3])
    trials=[('001.4.4-flat001-left-30-high','left'),('001.4.4-flat002-right-30-high','right'),
            ('001.4.6-flat001-left-24','left')]
    with (out/'historical-timeline.jsonl').open('x') as stream:
        for trial,slot in trials:
            result,records=analyze(prior/trial/'physical.jsonl',slot)
            print(json.dumps(result,ensure_ascii=False))
            for record in records:
                stream.write(json.dumps(record)+'\n')
