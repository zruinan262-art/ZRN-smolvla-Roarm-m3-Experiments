"""生成双球场景及可追溯的试验参数。"""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from scipy.spatial.transform import Rotation

from geometry import CENTER, PITCH, TABLE_Z, ROOT, OPEN, CLOSE, vertical


def add(parent, tag, value=None, **attributes):
    child = ET.SubElement(parent, tag, attributes)
    if value is not None:
        child.text = str(value)
    return child


def xyz(values):
    return ' '.join(f'{value:.9g}' for value in values)


def box(model, name, center, size, yaw=0):
    link = add(model, 'link', name=name)
    add(link, 'pose', xyz([*center, 0, 0, yaw]))
    for tag in ('collision', 'visual'):
        part = add(link, tag, name=f'{name}_{tag}')
        add(add(add(part, 'geometry'), 'box'), 'size', xyz(size))


def sensor_for(link, collision, topic):
    sensor = add(link, 'sensor', name='contact', type='contact')
    add(sensor, 'always_on', 'true')
    add(sensor, 'update_rate', 100)
    add(add(sensor, 'contact'), 'collision', collision)
    ros = add(add(sensor,'plugin',name=f'bumper_{collision}_{topic}',filename='libgazebo_ros_bumper.so'),'ros')
    add(ros, 'namespace', '/sim_world')
    add(ros, 'remapping', f'bumper_states:={topic}_contacts')


def sphere(world, slot, center, color, mass, mu, radius, kp):
    model = add(world, 'model', name=f'ball_{slot}')
    add(model, 'pose', xyz([*center, 0, 0, 0]))
    link = add(model, 'link', name='sphere')
    inertial = add(link, 'inertial')
    add(inertial, 'mass', mass)
    inertia = add(inertial, 'inertia')
    for key in ('ixx','iyy','izz','ixy','ixz','iyz'):
        add(inertia, key, .4 * mass * radius**2 if key[1] == key[2] else 0)
    for tag in ('collision', 'visual'):
        part = add(link, tag, name=f'ball_{tag}')
        add(add(add(part, 'geometry'), 'sphere'), 'radius', radius)
        if tag == 'collision':
            surface = add(part, 'surface')
            ode = add(add(surface, 'friction'), 'ode')
            for k in ('mu','mu2'):
                add(ode,k,mu)
            contact = add(add(surface, 'contact'), 'ode')
            for key, value in {'kp':kp,'kd':10,'max_vel':.05,'min_depth':.0001}.items():
                add(contact,key,value)
        else:
            material = add(part, 'material')
            for k in ('ambient','diffuse'):
                add(material, k, color)
    sensor_for(link, 'ball_collision', slot)


def generate(out, scene, mass, mu, radius, kp, controller_rate, solver, step, empty_control, native_probe, workbench, roll_plugin):
    tree = ET.parse(ROOT / 'worlds/roarm_sim009.world')
    world = tree.getroot().find('world')
    world.find('gravity').text = '0 0 -9.81'
    world.find('physics/max_step_size').text = str(step)
    world.find('physics/real_time_update_rate').text = str(round(.5/step))
    if solver != 'default':
        ode = add(world.find('physics'),'ode')
        solver_node = add(ode,'solver')
        add(solver_node,'type',solver)
    # 物理诊断只保留物理服务器和只读状态插件。
    world.remove(world.find("model[@name='overview_rgb']"))
    table = add(world,'model',name='workbench')
    add(table,'static','true')
    box(table,'top',[.33,0,TABLE_Z-.025],[.22,.34,.05])
    sensor_for(table.find('link'), 'top_collision', 'workbench')
    board = None
    if workbench == 'limited':
        board = add(world,'model',name='stops')
        add(board,'static','true')
    red, blue = '0.9 0.02 0.02 1', '0.02 0.09 0.9 1'
    colors = {'left':red,'right':blue} if scene == '001' else {'left':blue,'right':red}
    angle = math.asin(.05/math.hypot(*CENTER[:2]))
    center_angle = math.atan2(CENTER[1],CENTER[0])
    rows = {}
    height, thickness = .004, .002
    inner = math.sqrt(2*radius*height-height**2)+.002
    for sign, slot in ((1,'left'),(-1,'right')):
        yaw = sign*angle-center_angle
        rotation = Rotation.from_euler('z',yaw)
        center = rotation.apply(CENTER)
        center[2] = TABLE_Z+radius+.0002
        sphere(world,slot,center,colors[slot],mass,mu,radius,kp)
        if board is not None:
            for axis, suffix in ((0,'radial'),(1,'tangent')):
                for side in (-1,1):
                    offset = [0.,0.,0.]
                    offset[axis] = side*(inner+thickness/2)
                    offset[2] = TABLE_Z+height/2-center[2]
                    name = f'{slot}_{suffix}_{side+1}'
                    box(board,name,center+rotation.apply(offset),
                        [thickness,2*inner+2*thickness,height] if axis==0 else [2*inner,thickness,height],yaw)
                    sensor_for(board[-1], f'{name}_collision', 'stops')
        q = [yaw,*PITCH,0.]
        rows[slot] = {'color':'red' if colors[slot]==red else 'blue','center_m':center.tolist(),
                      'grasp':q,'approach':vertical(q,.015),
                      'lift':{str(mm):vertical(q,mm/1000) for mm in (10,30,50,105)}}
    params = {'tag':'DIAGNOSTIC_ONLY','scene':scene,'gravity_m_s2':9.81,'mass_kg':mass,'mu':mu,
              'radius_m':radius,'kp_N_m':kp,'table_z_m':TABLE_Z,'slots':rows,'workbench':workbench,
              'open_rad':OPEN,'close_rad':CLOSE}
    if board is not None:
        params.update(board_height_m=height,board_thickness_m=thickness,board_inside_half_span_m=inner)
    if roll_plugin:
        if empty_control or board is not None:
            raise ValueError("rolling probe requires the flat workbench")
        add(world,"plugin",name="rolling_pulse",filename=str(roll_plugin.resolve()))
    if empty_control:
        for tag in ("workbench","stops","ball_left","ball_right"):
            element = world.find(f"model[@name='{tag}']")
            if element is not None:
                world.remove(element)
    params["rolling_pulse"] = bool(roll_plugin)
    params["empty_control"] = empty_control
    params["native_read_only_j6_probe"] = native_probe
    if native_probe:
        plugin = ROOT/'logs/GZ-FAST-009/passive-native/libj6_native_probe.so'
        if not plugin.is_file():
            raise FileNotFoundError(plugin)
        add(world,'plugin',name='native_read_only_j6_probe',filename=str(plugin))
    ET.indent(tree)
    tree.write(out/'scene.world', encoding='utf8', xml_declaration=True)
    # 初始位置接口预置开夹及高于台面的姿态，避免原历史零开口启动冲击。
    model = ET.parse(ROOT/'urdf/roarm_m3_sim.urdf')
    initial = [*vertical([0.,*PITCH,0.],.035),OPEN]
    for joint,q in zip(model.getroot().findall('ros2_control/joint'),initial,strict=True):
        joint.find("state_interface[@name='position']/param").text = str(q)
    ET.indent(model)
    model.write(out/'model.urdf',encoding='utf8',xml_declaration=True)
    params['robot_initial_rad'] = initial
    params['controller_rate_hz'] = controller_rate
    params['ode_solver'] = solver
    params['physics_step_s'] = step
    original = (ROOT/'config/ros2_controllers_sim009.yaml').read_text()
    assert original.count('update_rate: 100') == 1
    (out/'controllers.yaml').write_text(original.replace('update_rate: 100',f'update_rate: {controller_rate}'))
    (out/'parameters.json').write_text(json.dumps(params,indent=2)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('scene',choices=['001','002'])
    p.add_argument('--mass',type=float,default=.010)
    p.add_argument('--mu',type=float,default=.6)
    p.add_argument('--radius',type=float,default=.015)
    p.add_argument('--kp',type=float,default=100000)
    p.add_argument('--controller-rate',type=int,choices=(100,1000),default=100)
    p.add_argument('--solver',choices=('default','world'),default='default')
    p.add_argument('--step',type=float,choices=(.001,.0005),default=.001)
    p.add_argument('--empty-control',action='store_true')
    p.add_argument('--native-probe',action='store_true')
    p.add_argument('--workbench',choices=('flat','limited'),default='flat')
    p.add_argument('--roll-plugin',type=Path)
    args = p.parse_args()
    generate(args.out,args.scene,args.mass,args.mu,args.radius,args.kp,args.controller_rate,args.solver,args.step,args.empty_control,args.native_probe,args.workbench,args.roll_plugin)
