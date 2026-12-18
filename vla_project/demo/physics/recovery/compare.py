"""计算历史和 Demo 的模型/世界差异，生成只读诊断副本。"""
import shutil
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root = Path.home()/'gazebo_learning/roarm_m3_sim'
prior = Path.home()/'roarm_ws/vla_project/outputs/VLA-DEMO-001/PHASE-02/001.4.3-empty-world-control'
out, mode, plugin = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
historical = mode in ('A', 'D')
model = root/'urdf/roarm_m3_sim.urdf' if historical else prior/'model.urdf'
world = root/'worlds/roarm_sim009.world' if mode=='A' else prior/'scene.world'
shutil.copyfile(model,out/'model.urdf')
shutil.copyfile(world,out/'base.world')
shutil.copyfile(root/'config/ros2_controllers_sim009.yaml' if historical else prior/'controllers.yaml',out/'controllers.yaml')
tree = ET.parse(world)
if mode=='F2':
    config = out/'controllers.yaml'
    text = config.read_text()
    assert text.count('    joints:') == 2
    config.write_text(text.replace('    joints:', '    set_last_command_interface_value_as_state_on_activation: false\n    joints:'))
if mode in ('F','F2'):
    ground = tree.getroot().find("world/model[@name='ground_plane']")
    ET.SubElement(ground,'pose').text = '0 0 -0.002 0 0 0'
ET.SubElement(tree.getroot().find('world'),'plugin',name='native_timeline',filename=str(plugin.resolve()))
tree.write(out/'scene.world',encoding='utf-8',xml_declaration=True)
launch=root/'launch/roarm_gazebo.launch.py'
if mode=='C':
    text=launch.read_text()
    # 分阶段组只加载 broadcaster，保留默认 hold_joints，禁止发送轨迹。
    text=text.replace('if not passive:\n        controllers.append("gripper_controller")',
                      'controllers = ["joint_state_broadcaster"]')
    (out/'staged.launch.py').write_text(text)
