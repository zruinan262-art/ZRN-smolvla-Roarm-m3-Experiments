"""对选择的候选重放静态扫掠，并重建历史碰撞点的 STL 近似。"""
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from geometry_candidates import MODEL, REF, CENTER, TABLE_Z, distance, nearest, transformed_jaws, ik
from audit_scene import posed_meshes, vertices
from inspect_jaws import intersections


def selected(row):
    diameter=row['diameter_mm']
    r=diameter/2000
    goal,approach=np.array(row['grasp_q']),np.array(row['aligned_q'])
    center=np.array(row['world_center_m'])
    forearm={'link1','link2','link3','link4','base_link'}
    meshes={name:vertices(name,MODEL) for name in (*forearm,'link5','gripper_link')}
    other=center.copy()
    other[1]=-.05
    clear_min={key:float('inf') for key in ('target_non_jaw','non_target_all','table_candidate')}
    for fraction in np.linspace(0,1,17):
        q=(1-fraction)*approach+fraction*goal
        for link,mesh in posed_meshes([*q,.8],meshes):
            pts=mesh.reshape(-1,3)
            lo,hi=pts.min(0),pts.max(0)
            def box_gap(point):
                return float(np.linalg.norm(np.maximum(np.maximum(lo-point,point-hi),0)))-r
            clear_min['non_target_all']=min(clear_min['non_target_all'],box_gap(other))
            if link in forearm:
                clear_min['target_non_jaw']=min(clear_min['target_non_jaw'],box_gap(center))
            if hi[0]>=.22 and lo[0]<=.44 and hi[1]>=-.17 and lo[1]<=.17:
                # 只收录与台面投影 AABB 相交的三角形。
                low,high=mesh.min(1),mesh.max(1)
                hit=(high[:,0]>=.22)&(low[:,0]<=.44)&(high[:,1]>=-.17)&(low[:,1]<=.17)
                if hit.any():
                    clear_min['table_candidate']=min(clear_min['table_candidate'],float(min(low[hit,2]))-TABLE_Z)
    root=np.array(row['contact_center_ref_m'])
    angles=np.linspace(row['open_rad'],row['close_rad'],13)
    closing=[]
    for angle in angles:
        world_jaws=dict(transformed_jaws([*goal,angle]))
        jaws=dict(transformed_jaws([*REF,angle]))
        fixed=intersections(jaws['link5'],root[0],root[2])
        moving=intersections(jaws['gripper_link'],root[0],root[2])
        closing.append({'angle':angle,
            'local_y_aperture_mm':1000*float(min(fixed)-max(moving)) if fixed.size and moving.size else None,
            'stationary_sphere_gap_mm':{name:1000*(distance(nearest(t,center),center)-r) for name,t in world_jaws.items()},
            'jaw_table_mm':1000*min(float(t[:,:,2].min())-TABLE_Z for t in world_jaws.values())})
    lifts={}
    for mm in (10,30,50,100,105):
        lifts[str(mm)]=ik(row['yaw_rad'],row['radial_adjustment_m'],row['height_adjustment_m']+mm/1000)
    return {'diameter_mm':diameter,'approach_min_AABB_mm':{k:1000*v if math.isfinite(v) else None for k,v in clear_min.items()},
            'closing_static_sweep':closing,'restricted_lift_IK':lifts}


def history(prior, summary):
    for data in map(json.loads,summary.read_text().splitlines()):
        directory=prior/data['trial']
        rows=[json.loads(line) for line in (directory/'physical.jsonl').read_text().splitlines()]
        first=[]
        for side,entry in data['first'].items():
            if not entry:
                continue
            joint=next(r for r in rows if r.get('event')=='joint' and r['t']==entry['joint_time'])
            jaw='link5' if side=='fixed' else 'gripper_link'
            closest=nearest(dict(transformed_jaws(joint['q']))[jaw],np.array(entry['xyz']))
            first.append({'side':side,'t_s':entry['t']/1e9,'j6_rad':entry['j6_rad'],
                'q_rad':joint['q'],'ball_world_estimate_m':entry['xyz'],
                'nearest_STL_point_estimate_m':closest.tolist(),'ball_sample_offset_ms':(entry['ball_time']-entry['t'])/1e6,
                'joint_sample_offset_ms':(entry['joint_time']-entry['t'])/1e6,
                'gazebo_normals':entry['contacts'][side]['normals']})
        print(json.dumps({'trial':data['trial'],'historic_first_contacts':first,'point_source':'STL reconstruction, not raw Gazebo'}))


if __name__=='__main__':
    prior,out=map(Path,sys.argv[1:])
    for mm in (30,24,20):
        print(json.dumps(selected(json.loads((out/f'candidate-{mm}-stl.json').read_text()))))
    history(prior,out/'historical-contact-summary.jsonl')
