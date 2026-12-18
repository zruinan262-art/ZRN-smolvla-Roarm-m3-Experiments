"""生成 F 基线或项目控制器对照副本。"""
from pathlib import Path
import sys
import subprocess
import xml.etree.ElementTree as ET

out, prior, native = map(Path, sys.argv[1:4])
mode = sys.argv[4]
(out/'model.urdf').write_bytes((prior/'model.urdf').read_bytes())
config=(prior/'controllers.yaml').read_text()
if mode.startswith('seed'):
    assert config.count('type: joint_trajectory_controller/JointTrajectoryController') == 2
    config=config.replace('type: joint_trajectory_controller/JointTrajectoryController',
                          'type: vla_startup_seed/SeededJTC')
(out/'controllers.yaml').write_text(config)
integrated = mode.startswith('seed-flat')
if integrated:
    script = Path(__file__).resolve().parents[1]/'scene.py'
    cmd=['/usr/bin/python3','-B',str(script),str(out),mode[9:12]]
    if mode.endswith('-24'):
        cmd+=['--radius','0.012']
    elif mode.endswith('-20'):
        cmd+=['--radius','0.010']
    subprocess.run(cmd,check=True)
world=ET.parse(out/'scene.world' if integrated else prior/'scene.world')
physical=world.getroot().find('world')
if integrated:
    ground=physical.find("model[@name='ground_plane']")
    ET.SubElement(ground,'pose').text='0 0 -0.002 0 0 0'
    ET.SubElement(physical,'plugin',name='native_timeline')
    config=(prior/'controllers.yaml').read_text()
    (out/'controllers.yaml').write_text(config.replace(
        'type: joint_trajectory_controller/JointTrajectoryController','type: vla_startup_seed/SeededJTC'))
for item in physical.findall('plugin'):
    if item.get('name')=='native_timeline':
        item.set('filename',str(native.resolve()))
        break
else:
    raise RuntimeError('expected F timeline')
models={'ground_plane','workbench','ball_left','ball_right'} if integrated else {'ground_plane'}
assert {m.get('name') for m in physical.findall('model')} == models
assert physical.findtext('gravity') == '0 0 -9.81'
world.write(out/'scene.world',encoding='utf-8',xml_declaration=True)
