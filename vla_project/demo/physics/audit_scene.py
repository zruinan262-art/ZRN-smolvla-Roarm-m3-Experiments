"""对两场景结构和已规划轨迹做保守的离散碰撞筛查。"""
import itertools
import json
from pathlib import Path
import sys
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

import numpy as np
from scipy.spatial.transform import Rotation

from geometry import MODEL, JOINTS, original_geometry, values


def vertices(link, model):
    collision = model.find(f"link[@name='{link}']/collision")
    mesh = collision.find('geometry/mesh')
    path = Path(urlparse(mesh.get('filename')).path)
    raw = np.frombuffer(path.read_bytes(), offset=84,
                        dtype=[('vertices','<f4',(4,3)),('attribute','<u2')])
    points = raw['vertices'][:,1:,:]*values(mesh,'scale')
    origin = collision.find('origin')
    rot = Rotation.from_euler('xyz',values(origin,'rpy'))
    return rot.apply(points.reshape(-1,3)).reshape(-1,3,3)+values(origin,'xyz')


def posed_meshes(q, meshes):
    base = MODEL.find("joint[@name='world_to_base_link']/origin")
    pos = values(base,'xyz')
    rot = Rotation.from_euler('xyz',values(base,'rpy'))
    yield 'base_link',meshes['base_link']+pos
    for joint, angle in zip(JOINTS,q,strict=True):
        origin = joint.find('origin')
        pos = pos + rot.apply(values(origin,'xyz'))
        rot = rot*Rotation.from_euler('xyz',values(origin,'rpy'))*Rotation.from_rotvec(
            values(joint.find('axis'),'xyz')*angle)
        name = joint.find('child').get('link')
        local = meshes[name]
        yield name,rot.apply(local.reshape(-1,3)).reshape(-1,3,3)+pos


def boxes(world):
    for model_name in ('workbench','stops'):
        for link in world.findall(f"model[@name='{model_name}']/link"):
            pose = np.fromstring(link.findtext('pose'),sep=' ')
            size = np.fromstring(link.findtext('collision/geometry/box/size'),sep=' ')
            yield link.get('name'),pose[:3],Rotation.from_euler('z',-pose[-1]),size/2


def sweep(cfg, world, meshes):
    # 每枚三角形在挡板局部坐标中的 AABB。相交只表示需进一步检查。
    fixtures = list(boxes(world))
    for slot, data in cfg['slots'].items():
        g = data['grasp']
        opening,closing = cfg['open_rad'],cfg['close_rad']
        home = cfg['robot_initial_rad']
        lifted = [*data['lift']['105'],closing]
        poses = [home,[*data['approach'],opening],[*g,opening],[*g,closing]]
        poses += [[*data["lift"][str(mm)],closing] for mm in (10,30,50,105)]
        poses += [[*lifted[:5],opening]]
        minimum = float('inf')
        hit = set()
        for first,last in itertools.pairwise(poses):
            for u in np.linspace(0,1,17):
                q = (1-u)*np.array(first)+u*np.array(last)
                for link,triangles in posed_meshes(q,meshes):
                    lo = triangles.min(axis=1)
                    hi = triangles.max(axis=1)
                    for name,center,rotation,half in fixtures:
                        gap = lo[:,2]-(center[2]+half[2])
                        mask = ((gap <= .01)&(hi[:,2]>=center[2]-half[2])&
                                np.all(lo[:,:2]<=center[:2]+np.linalg.norm(half[:2]),axis=1)&
                                np.all(hi[:,:2]>=center[:2]-np.linalg.norm(half[:2]),axis=1))
                        if not mask.any():
                            continue
                        selected = triangles[mask]
                        local = rotation.apply((selected-center).reshape(-1,3)).reshape(-1,3,3)
                        lo_box,hi_box = local.min(axis=1),local.max(axis=1)
                        horizontal = np.all((lo_box[:,:2]<=half[:2])&(hi_box[:,:2]>=-half[:2]),axis=1)
                        if np.any(horizontal):
                            minimum = min(minimum,float(min(lo_box[horizontal,2]-half[2])))
                        if np.any(horizontal&(lo_box[:,2]<=half[2])&(hi_box[:,2]>=-half[2])):
                            hit.add((link,name))
        print(json.dumps({'slot':slot,'box_overlap_candidates':sorted(hit),
                          'sampled_clearance_m':minimum if np.isfinite(minimum) else None}))


if __name__ == '__main__':
    a,b = map(Path,sys.argv[1:3])
    root, alternate = [ET.parse(p/'scene.world').getroot() for p in (a,b)]
    world = root.find('world')
    for key in ('left','right'):
        for element in (root,alternate):
            tags = element.findall(f".//model[@name='ball_{key}']/link/visual/material/*")
            assert tags
            for t in tags:
                t.text = 'color'
    assert ET.tostring(root)==ET.tostring(alternate)
    cfg = json.loads((a/'parameters.json').read_text())
    assert np.isclose(np.linalg.norm(np.diff([d['center_m'] for d in cfg['slots'].values()],axis=0)), .1)
    assert world.findtext('gravity') == '0 0 -9.81'
    hashes = original_geometry()
    sim = ET.parse(a/'model.urdf').getroot()
    assert (a/'model.urdf').read_bytes() == (b/'model.urdf').read_bytes()
    for link in hashes:
        assert ET.tostring(sim.find(f"link[@name='{link}']/collision")) == ET.tostring(
            MODEL.find(f"link[@name='{link}']/collision"))
    print(json.dumps({'same_physics_except_colors':True,'center_spacing_m':.1,'gravity':-9.81,
                      'collision_meshes_same':True}),flush=True)
    sweep(cfg,world,{name:vertices(name,sim) for name in hashes})
