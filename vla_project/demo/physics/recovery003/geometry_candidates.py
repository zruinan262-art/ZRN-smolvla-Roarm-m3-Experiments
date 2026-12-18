"""基于原始 STL 的三维球面间隙与受限 IK 筛查。"""
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from geometry import MODEL, JOINTS, PITCH, TABLE_Z, link5_pose, nearest, original_geometry, transformed_jaws, values

REF=[0.,*PITCH,0.]
CENTER=np.array([.274528687,.05])
FIXED=dict(transformed_jaws([*REF,.8]))['link5']
MOVING=dict(transformed_jaws([*REF,0.]))['gripper_link']
POS,ROT=link5_pose(REF)
JOINT=JOINTS[-1].find('origin')
AXIS_ORIGIN=POS+ROT.apply(values(JOINT,'xyz'))
AXIS=(ROT*Rotation.from_euler('xyz',values(JOINT,'rpy'))).apply([0,0,1])


def moving_near(point, angle):
    rot=Rotation.from_rotvec(AXIS*angle)
    near=nearest(MOVING,AXIS_ORIGIN+rot.inv().apply(point-AXIS_ORIGIN))
    return AXIS_ORIGIN+rot.apply(near-AXIS_ORIGIN)


def distance(mesh_point,point):
    return float(np.linalg.norm(mesh_point-point))


def candidate(mm,x,z):
    r=mm/2000
    actual_z=TABLE_Z+r-.000101
    shift=actual_z-z
    if .195068+shift-TABLE_Z<.002:
        return None
    def fixed_gap(y):
        p=np.array([x,y,z])
        return distance(nearest(FIXED,p),p)-r
    try:
        y=brentq(fixed_gap,-.028,.015,xtol=1e-7)
    except ValueError:
        return None
    tangency=np.array([x,y,z])
    fixed=nearest(FIXED,tangency)
    try:
        close=brentq(lambda angle:distance(moving_near(tangency,angle),tangency)-r,.05,.8,xtol=1e-6)
    except ValueError:
        return None
    moving=moving_near(tangency,close)
    n_fixed=(tangency-fixed)/r
    n_moving=(tangency-moving)/r
    opposition=math.degrees(math.acos(np.clip(-n_fixed@n_moving,-1,1)))
    # 微小固定侧净空用于下探，闭合时才容许球体向固定侧移动。
    target=tangency+n_fixed*.00045
    gap_open=distance(moving_near(target,.8),target)-r
    if gap_open<.002:
        return None
    nx,ny,nz=target
    radial=math.sqrt(float(CENTER@CENTER)-ny**2)
    translation=radial-nx
    yaw=math.atan2(CENTER[1],CENTER[0])-math.atan2(ny,radial)
    shift=actual_z-nz
    final=ik(yaw,translation,shift)
    approach=ik(yaw,translation,shift+.035)
    tcp_offset=values(MODEL.find("joint[@name='link5_to_hand_tcp']/origin"),'xyz')
    fp,fr=link5_pose(final)
    tcp=fp+fr.apply(tcp_offset)
    gaps=path_gaps(final,approach,np.r_[CENTER,actual_z],r)
    if gaps['min_jaw_ball_mm']<.15 or gaps['min_jaw_table_mm']<1.5:
        return None
    close_target=round(close-.012,5)
    return {'diameter_mm':mm,'contact_center_ref_m':tangency.tolist(),'world_center_m':[ *CENTER,actual_z],
            'tcp_world_m':tcp.tolist(),'fixed_point_ref_m':fixed.tolist(),'moving_point_ref_m':moving.tolist(),
            'fixed_normal':n_fixed.tolist(),'moving_normal':n_moving.tolist(),
            'opposition_deg':opposition,'yaw_rad':yaw,'radial_adjustment_m':translation,
            'height_adjustment_m':shift,'open_rad':.8,'tangent_j6_rad':close,
            'open_fixed_gap_mm':1000*(distance(nearest(FIXED,target),target)-r),
            'open_moving_gap_mm':1000*gap_open,'close_rad':close_target,
            'aligned_q':approach,'grasp_q':final,
            'static_closed_moving_gap_mm':1000*(distance(moving_near(target,close_target),target)-r),**gaps}


def ik(yaw, radial, dz):
    rot=Rotation.from_euler('z',yaw)
    target=rot.apply(POS+[radial,0,dz])
    limits=[joint.find('limit') for joint in JOINTS[1:4]]
    def error(p):
        actual,_=link5_pose([yaw,*p,0.])
        return [*(actual-target),sum(p)-sum(PITCH)]
    result=least_squares(error,PITCH,bounds=([float(x.get('lower')) for x in limits],
         [float(x.get('upper')) for x in limits]),gtol=1e-12)
    if np.linalg.norm(result.fun)>.0001:
        raise ValueError('restricted IK residual exceeds 0.1 mm')
    return [yaw,*result.x.tolist(),0.]


def path_gaps(final,approach,center,r):
    # Sample the actual joint-interpolated descent, including its curved FK path.
    ball=float('inf')
    table=float('inf')
    for fraction in np.linspace(0,1,9):
        q=(1-fraction)*np.array(approach)+fraction*np.array(final)
        for _,mesh in transformed_jaws([*q,.8]):
            ball=min(ball,distance(nearest(mesh,center),center)-r)
            table=min(table,float(mesh[:,:,2].min())-TABLE_Z)
    return {'min_jaw_ball_mm':1000*ball,'min_jaw_table_mm':1000*table}


if __name__=='__main__':
    out=Path(sys.argv[1])
    print(json.dumps({'official_mesh_sha256':original_geometry()}))
    all_rows=[]
    for mm in (30,24,20):
        rows=[]
        for x in (.266,.270,.274,.278,.282,.286,.289,.292):
            for z in (.198,.201,.204,.207):
                try:
                    row=candidate(mm,x,z)
                except ValueError:
                    continue
                if row:
                    rows.append(row)
        rows.sort(key=lambda x:(x['opposition_deg'],abs(x['static_closed_moving_gap_mm'])))
        all_rows.extend(rows)
        print(json.dumps({'diameter':mm,'feasible_sampled':len(rows),'best':rows[:6]},ensure_ascii=False),flush=True)
    (out/'geometry-candidates.json').write_text(json.dumps(all_rows,indent=2)+'\n')
