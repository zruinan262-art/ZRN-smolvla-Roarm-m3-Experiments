"""原始碰撞网格、球面间隙和受限竖直路径诊断。"""
import json
from pathlib import Path
from urllib.parse import urlparse
import hashlib
import xml.etree.ElementTree as ET

import numpy as np
from scipy.optimize import brentq, least_squares
from scipy.spatial.transform import Rotation

from inspect_jaws import MODEL, ROOT, JOINTS, transformed_jaws, values

PITCH = [.08, 2.548, -1.0572]
CENTER = np.array([.279, -.005, .205])
TABLE_Z = .190
OPEN = .80
CLOSE = .46
RADIUS = .015


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def original_geometry():
    original = ET.parse(ROOT / 'original/roarm_m3_expanded.urdf').getroot()
    official = Path.home() / 'roarm_ws/src/roarm_main/roarm_description/meshes/roarm_m3'
    result = {}
    for link in MODEL.findall('link'):
        for col in link.findall('collision'):
            ref = original.find(f"link[@name='{link.get('name')}']/collision")
            assert ref is not None
            for part in ('origin', 'geometry/mesh'):
                assert col.find(part).attrib == ref.find(part).attrib
            mesh = Path(urlparse(col.find('geometry/mesh').get('filename')).path)
            result[link.get('name')] = digest(mesh)
            assert result[link.get('name')] == digest(official / mesh.name)
    for joint in JOINTS:
        ref = original.find(f"joint[@name='{joint.get('name')}']")
        for part in ('origin', 'axis', 'parent', 'child'):
            assert joint.find(part).attrib == ref.find(part).attrib
        for key in ('lower', 'upper'):
            assert float(joint.find('limit').get(key)) == float(ref.find('limit').get(key))
    return result


def nearest(triangles, center):
    # 最短点取三角面内投影或三条有限边上的最近点。
    a, b, c = np.moveaxis(triangles, 1, 0)
    u, v = b-a, c-a
    dot = lambda x, y: np.einsum('ij,ij->i', x, y)
    uu, vv, uv = dot(u, u), dot(v, v), dot(u, v)
    area = uu*vv - uv**2
    lhs, rhs = dot(center-a, u), dot(center-a, v)
    s = np.divide(lhs*vv-rhs*uv, area, out=np.zeros_like(area), where=area > 1e-22)
    t = np.divide(rhs*uu-lhs*uv, area, out=np.zeros_like(area), where=area > 1e-22)
    projected = a+s[:, None]*u+t[:, None]*v
    inside = (s >= 0) & (t >= 0) & (s+t <= 1) & (area > 1e-22)
    candidates = [projected[inside]]
    for p, q in ((a,b),(b,c),(c,a)):
        d = q-p
        dd = dot(d,d)
        f = np.divide(dot(center-p,d), dd, out=np.zeros_like(dd), where=dd > 0)
        candidates.append(p+np.clip(f,0,1)[:,None]*d)
    points = np.concatenate(candidates)
    return points[np.argmin(np.linalg.norm(points-center, axis=1))]


def link5_pose(q):
    xyz = values(MODEL.find("joint[@name='world_to_base_link']/origin"), 'xyz')
    rot = Rotation.identity()
    for joint, angle in zip(JOINTS[:5], q):
        origin = joint.find('origin')
        xyz += rot.apply(values(origin, 'xyz'))
        rot = rot * Rotation.from_euler('xyz', values(origin,'rpy')) * Rotation.from_rotvec(values(joint.find('axis'),'xyz')*angle)
    return xyz, rot


def vertical(q, dz):
    start, _ = link5_pose(q)
    pitch = sum(q[1:4])
    def error(p):
        end, _ = link5_pose([q[0], *p, q[4]])
        return [end[0]-start[0], end[2]-start[2]-dz, sum(p)-pitch]
    limits = [joint.find('limit') for joint in JOINTS[1:4]]
    solved = least_squares(error, q[1:4], bounds=([float(x.get('lower')) for x in limits],
                                                [float(x.get('upper')) for x in limits]), gtol=1e-12)
    if np.linalg.norm(solved.fun) > .0001:
        raise ValueError(f'竖直 IK 未收敛: {dz}: {solved.fun}')
    return [q[0], *solved.x.tolist(), q[4]]


if __name__ == '__main__':
    print(json.dumps({'official_collision_mesh_sha256': original_geometry(),
                      'j6': {key: JOINTS[-1].find(key).attrib for key in ('origin','axis','limit')}}))
    for angle in [OPEN, .60, .54, .50, CLOSE, .42, .38]:
        row = {}
        for name, triangles in transformed_jaws([0,*PITCH,0,angle]):
            point = nearest(triangles, CENTER)
            direction = CENTER-point
            distance = np.linalg.norm(direction)
            row[name] = {'distance_mm':1000*distance,'normal_toward_center':(direction/distance).tolist(),
                         'point_m':point.tolist(),'lowest_z_m':float(triangles[:,:,2].min())}
        print(json.dumps({'j6_rad':angle,'center_m':CENTER.tolist(),'jaws':row}))
    for diameter in [30,26,24,20]:
        radius = diameter/2000
        center = np.array([CENTER[0],.010025-radius,TABLE_Z+radius])
        def closest(angle):
            return {name:nearest(mesh,center) for name,mesh in transformed_jaws([0,*PITCH,0,angle])}
        def moving_gap(angle):
            return np.linalg.norm(center-closest(angle)['gripper_link'])-radius
        try:
            angle = brentq(moving_gap,.10,OPEN,xtol=.00001)
        except ValueError:
            print(json.dumps({'diameter_mm':diameter,'contact_candidate':'no root in tested interval'}))
            continue
        points = closest(angle)
        directions = {name:(center-point)/np.linalg.norm(center-point) for name,point in points.items()}
        misalignment = np.degrees(np.arccos(np.clip(-directions['link5']@directions['gripper_link'],-1,1)))
        print(json.dumps({'diameter_mm':diameter,'candidate_j6_rad':angle,
                          'center_m':center.tolist(),
                          'fixed_gap_mm':1000*(np.linalg.norm(center-points['link5'])-radius),
                          'opposition_error_deg':float(misalignment),'two_mu_point_cones_deg':float(2*np.degrees(np.arctan(.2)))}))
    for dz in [.015,.01,.03,.05,.10,.105]:
        try:
            print(json.dumps({'vertical_m':dz,'q':vertical([0,*PITCH,0],dz)}))
        except ValueError as exc:
            print(json.dumps({'vertical_m':dz,'failure':str(exc)}))
