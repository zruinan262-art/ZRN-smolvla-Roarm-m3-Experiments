"""Align raw 1 ms physics samples and measured ROS events without interpolation."""
import bisect
import json
from pathlib import Path
from statistics import median
import sys

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import JOINTS, link5_pose, values

NS=1_000_000_000


def ns(value):
    return round(float(value)*NS)


def nearest(t,keys,rows,limit):
    i=bisect.bisect_left(keys,t)
    if not keys:
        return None
    k=min(keys[max(0,i-1):i+1],key=lambda x:abs(t-x))
    return rows[k] if abs(t-k)<=limit else None


def force(row, native, ball):
    if native is None or ball is None:
        return None
    first=row['pair'][0]
    target=first.startswith('ball_')
    if target:
        orient=Rotation.from_quat(ball['orientation'])
    elif '::link5::' in first:
        _,orient=link5_pose(native['q'][:5])
    elif '::gripper_link::' in first:
        _,orient=link5_pose(native['q'][:5])
        j=JOINTS[-1]
        orient=orient*Rotation.from_euler('xyz',values(j.find('origin'),'rpy'))*Rotation.from_rotvec(
            values(j.find('axis'),'xyz')*native['q'][-1])
    elif first.startswith('workbench::'):
        orient=Rotation.identity()
    else:
        return None
    raw=np.asarray(row.get('wrenches',row.get('forces')))
    if len(raw)==0:
        return None
    applied=orient.apply(raw)*(1 if target else -1)
    normals=np.asarray(row['normals'])
    if len(normals)!=len(applied):
        return None
    # Contact normals point toward collision1. Orient them into the ball for signed compressive force.
    normals*=1 if target else -1
    compressive=np.einsum('ij,ij->i',applied,normals)
    tangent=applied-compressive[:,None]*normals
    torque=None
    points=row.get('points')
    if points and len(points)==len(applied):
        torque=np.cross(np.asarray(points)-ball['xyz'],applied).sum(0).tolist()
    return dict(force_world_N=applied.sum(0).tolist(),compression_N=float(compressive.sum()),
                tangential_world_N=tangent.sum(0).tolist(),lever_torque_Nm=torque,
                ball_alignment_ms=(ball['t']-row['t'])/1e6,native_alignment_ms=(native['t']-row['t'])/1e6)


def analyze(directory,out):
    rows=[json.loads(l) for l in (directory/'physical.jsonl').open()]
    guard=next(r for r in rows if r.get('event')=='native_motion_violation')
    start,stop=ns(guard['t'])-100_000_000,ns(guard['t'])+100_000_000
    native={}
    previous=None
    for line in (directory/'launch.log').open(errors='replace'):
        if 'NATIVE_SAMPLE ' not in line:
            continue
        stamp,*fields=line.split('NATIVE_SAMPLE ',1)[1].split()
        t=ns(stamp)
        qv=[float(x) for x in fields[:12]]
        q=qv[::2]
        diff_vec=None if previous is None else ((np.array(q)-previous[1])*NS/(t-previous[0])).tolist()
        native[t]={'t':t,'q':q,'v':qv[1::2],'diff_rad_s':diff_vec}
        previous=(t,np.array(q))
    target=next(r['slot'] for r in rows if r.get('event')=='jaw_points')
    balls={r['t']:r for r in rows if r.get('event')=='ball' and r['key']==target}
    relative={r['t']:r for r in rows if r.get('event')=='ball' and r['key']=='relative'}
    joints={r['t']:r for r in rows if r.get('event')=='joint'}
    goal=next(r for r in rows if r.get('event')=='goal' and r['phase']=='lift')
    close=next(r for r in rows if r.get('event')=='goal' and r['phase']=='close')
    refs=[json.loads(l) for l in (directory/'trace.jsonl').open()]
    refs=[r for r in refs if r.get('event')=='jtc_reference' and r.get('names')==['link5_to_gripper_link']]
    contacts={}
    prehold={}
    bn=list(sorted(balls))
    np_times=list(sorted(native))
    for r in rows:
        event=r.get('event')
        if r.get('slot')!=target or not (event=='jaw_points' or event=='contact' and any(
                'workbench::' in x for x in r.get('pair',[]))):
            continue
        t=r['t']
        if r['phase']!='prehold' and not start<=t<=stop:
            continue
        side='table' if event=='contact' else 'moving' if any('::gripper_link::' in x for x in r['pair']) else 'fixed'
        f=force(r,nearest(t,np_times,native,5_000_000),nearest(t,bn,balls,45_000_000))
        event_row={'side':side,'raw':r,'estimated':f}
        if r['phase']=='prehold' and f:
            key=t,side
            old=prehold.get(key)
            if old is None or abs(old['compression_N'])<abs(f['compression_N']):
                prehold[key]=f
        if start<=t<=stop:
            contacts.setdefault(t,[]).append(event_row)
    bytime={side:{t:f for (t,s),f in prehold.items() if s==side} for side in ['fixed','moving','table']}
    paired=[]
    for t in sorted(set.intersection(*(set(v) for v in bytime.values()))):
        f={side:v[t] for side,v in bytime.items()}
        paired.append({'t':t,'jaw_signed_z_N':sum(f[s]['force_world_N'][2] for s in ('fixed','moving')),
                       'table_z_N':f['table']['force_world_N'][2],**f})
    with (out/f'{directory.name}-1ms.jsonl').open('w') as stream:
        for t in sorted(set(range(start,stop+1,1_000_000))|{t for t in set(contacts)|set(balls)|set(relative)|set(joints) if start<=t<=stop}):
            print(json.dumps({'t':t,'native':native.get(t),'joint':joints.get(t),'ball':balls.get(t),
                'ball_relative':relative.get(t),'contacts':contacts.get(t,[]) }),file=stream)
    cancel=next(r for r in rows if r.get('event')=='cancel')
    def stats(series):
        return {'min':min(series),'median':median(series),'max':max(series)} if series else None
    print(json.dumps(dict(trial=directory.name,guard=guard,arm_goal=goal,scheduled_start_ns=goal['stamp']+150_000_000,
        hold_command_from_close_rad=close['q'][-1],last_reference_before_physical=refs[-1] if refs else None,
        has_reference_during_lift=any(r['sim_ns']>=goal['stamp'] for r in refs),cancel=cancel,
        actual_ball_z_near_guard=nearest(ns(guard['t']),bn,balls,45_000_000),
        nominal_contact_dedup='one maximum normal magnitude row per pair+header timestamp; near-time kinematic alignment',
        prehold_force_stats={s:{k:stats([v[k] if k=='compression_N' else v[k][2] for v in table.values()])
                                 for k in ('compression_N','force_world_N','tangential_world_N')}
                             for s,table in bytime.items()},
        signed_jaw_vertical_N=stats([r['jaw_signed_z_N'] for r in paired]),
        table_vertical_N=stats([r['table_z_N'] for r in paired]),paired_frames=len(paired),
        max_estimated_lever_torque_Nm=max((np.linalg.norm(v['lever_torque_Nm'])
            for v in prehold.values() if v['lever_torque_Nm'] is not None),default=None),
        native_coverage_before_ms=sum(start<=t<ns(guard['t']) for t in native),
        native_coverage_after_ms=sum(ns(guard['t'])<t<=stop for t in native),
        force_raw_torque_available=False, cancellation_sim_time_available=False),ensure_ascii=False))


if __name__=='__main__':
    prior,out=map(Path,sys.argv[1:])
    for directory in sorted(prior.glob('001*')):
        if '-30-endpoint' not in directory.name:
            analyze(directory,out)
