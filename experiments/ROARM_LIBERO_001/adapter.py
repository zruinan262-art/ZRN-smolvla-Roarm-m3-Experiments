"""Custom LIBERO task with an integrated 5+1 position-controlled manipulator."""
from model import *
import sys
sys.path.insert(0,str(ROOT/"repo"))
from robosuite.models.robots.manipulators.manipulator_model import ManipulatorModel
from robosuite.models.robots.robot_model import create_robot
from robosuite.models.base import MujocoXML
from robosuite.environments.base import MujocoEnv
from libero.libero.envs.bddl_base_domain import register_problem
from libero.libero.envs.bddl_base_domain import TASK_MAPPING
Libero_Tabletop_Manipulation=TASK_MAPPING['libero_tabletop_manipulation']
from libero.libero.envs.env_wrapper import ControlEnv
from libero.libero.envs.bddl_utils import robosuite_parse_problem

HOME=np.array([0.,.35,1.54,np.pi-.35-1.54,0.,.94])
PICK=np.array([.260,-.0105])
ANGLE=.85
BOX=np.array([[np.cos(ANGLE),-np.sin(ANGLE)],[np.sin(ANGLE),np.cos(ANGLE)]])@PICK
HALF=.016
INNER=.070
FLOOR=.006
WALL=.051

def make_assets():
    root=compat()
    world=root.find('worldbody')
    base=world.find('body')
    world.remove(base)
    root.remove(root.find('keyframe'))
    robot=ET.Element('mujoco',model='RoArmM3S')
    ET.SubElement(robot,'compiler',angle='radian',autolimits='true')
    ET.SubElement(robot,'worldbody').append(base)
    for tag in ('actuator','contact'):
        robot.append(root.find(tag))
        root.remove(root.find(tag))
    assets=ET.SubElement(robot,'asset')
    for mat in list(root.find('asset')):
        if mat.get('name') in ('servo','metal','tube','white','pcb'):
            assets.append(mat)
            root.find('asset').remove(mat)
    for joint in base.iter('joint'):
        joint.attrib.update(damping='0.18',armature='0.004',frictionloss='0.025',limited='true')
    for geom in base.iter('geom'):
        cls=geom.attrib.pop('class',None)
        if cls:
            geom.attrib.update(group='1',density='0',contype='0',conaffinity='0')
            geom.attrib.setdefault('material','white' if cls=='visual' else cls)
        else:
            geom.attrib.update(group='0',density='1200',rgba='0 0 0 0')
    root.remove(root.find('default'))
    hand=base.find(".//body[@name='link5']")
    jaw=hand.find('body')
    hand.find("geom[@name='hand']").set('fromto','0 0 0.010 0 0 0.053')
    jaw.remove(jaw.find("geom[@name='jaw']"))
    # Shape two finger pads tangent at the nominal gripping aperture.
    for parent,name,pos,rot in [(hand,'fixed','-.010 .009 .103',0),
                                (jaw,'moving','.059 .00425 -.00982',-.48)]:
        ET.SubElement(parent,'geom',name=name,type='box',pos=pos,group='1',
            size=' .0045 .013 .012' if parent is hand else '.012 .0045 .013',
            euler=vec([0,0,rot]),rgba='.12 .16 .2 1',mass='.008',friction='1.4 .005 .0001',
            condim='4',solref='.006 1')
    ET.SubElement(jaw,'geom',type='box',name='moving_stem',pos='.026 .012 -.010',size='.025 .003 .009',
                  group='1',material='metal',mass='.012')
    ET.SubElement(hand,'geom',type='box',name='fixed_stem',pos='-.010 .009 .077',size='.003 .010 .015',
                  group='1',material='metal',mass='.01')
    from wrist import attach
    attach(hand)
    ET.ElementTree(robot).write(ASSET/'robot.xml')
    table=world.find("geom[@name='table']")
    table.attrib.update(type='box',size='.45 .41 .025',pos='.16 .04 -.025')
    world.find('camera').attrib.update(name='front',pos='.66 -.55 .56',
        xyaxes='.78 .625 0 -.30 .375 .877',fovy='39')
    cube=ET.SubElement(world,'body',name='red_cube',pos=vec([*PICK,HALF+.0001]))
    ET.SubElement(cube,'freejoint',name='cube_free')
    ET.SubElement(cube,'geom',name='cube',type='box',size=vec([HALF]*3),mass='.024',
                  rgba='.88 .035 .022 1',friction='1 .005 .0001',condim='4',solref='.006 1')
    box=ET.SubElement(world,'body',name='box',pos=vec([*BOX,0]))
    def panel(name,p,s):
        ET.SubElement(box,'geom',name=name,type='box',pos=vec(p),size=vec(s),
                      rgba='.075 .44 .59 1',solref='.006 1')
    panel('floor',[0,0,FLOOR/2],[INNER,INNER,FLOOR/2])
    for i in [-1,1]:
        panel('x'+str(i),[i*(INNER+.003),0,WALL/2],[.003,INNER+.006,WALL/2])
        panel('y'+str(i),[0,i*(INNER+.003),WALL/2],[INNER,.003,WALL/2])
    root.find('option').attrib.update(cone='elliptic',impratio='5')
    ET.ElementTree(root).write(ASSET/'arena.xml')

class RoArmM3S(ManipulatorModel):
    arm_type='single'
    _eef_name='link5'
    default_mount=None
    default_gripper=None
    init_qpos=HOME
    def __init__(self,idn=0):
        super().__init__(str(ASSET/'robot.xml'),idn=idn)
        for geom in self.worldbody.iter('geom'):
            if geom.get('group')=='0':
                geom.set('group','3')

def build():
    make_assets()
    robot=create_robot('RoArmM3S')
    scene=MujocoXML(str(ASSET/'arena.xml'))
    scene.merge(robot)
    return robot,scene

class RoArm_Cube(Libero_Tabletop_Manipulation):
    """LIBERO goal conjunction, reward and step, with a custom robosuite model lifecycle."""
    action_dim=6
    _setup_observables=MujocoEnv._setup_observables
    _visualizations=set()
    def __init__(self,bddl_file_name,robots,control_freq=25,**kwargs):
        assert robots==['RoArmM3S']
        self.parsed_problem=robosuite_parse_problem(bddl_file_name)
        self.obj_of_interest=self.parsed_problem['obj_of_interest']
        self.reward_scale=1.
        MujocoEnv.__init__(self,has_offscreen_renderer=False,control_freq=control_freq,hard_reset=False)

    def _load_model(self):
        robot,self.model=build()
        self.robots=[robot]

    def _setup_references(self):
        self.m,self.d=self.sim.model._model,self.sim.data._data
        self.ids=self.m.jnt_qposadr[self.m.actuator_trnid[:,0]]
        assert self.ids.tolist()==list(range(7,13))

    def visualize(self,vis_settings):
        pass

    def _reset_internal(self):
        MujocoEnv._reset_internal(self)
        self.d.qpos[self.ids]=HOME
        self.d.ctrl[:]=HOME
        self.streak=0
        self.flags=dict(inside=False,released=False,stable=False)

    @property
    def action_spec(self):
        return self.m.actuator_ctrlrange.T.copy()

    def _get_observations(self,force_update=False):
        return dict(joints=self.d.qpos[self.ids],cube=self.d.qpos[:7].copy(),
                    box=BOX.copy(),velocity=self.d.qvel[:6].copy())

    def _pre_action(self,action,policy_step=False):
        if policy_step:
            if np.shape(action)!=(6,) or not np.isfinite(action).all():
                raise ValueError('expected six finite absolute joint targets (rad)')
            self.d.ctrl[:]=np.clip(action,*self.action_spec)

    def contacts(self):
        cube=self.m.geom('cube').id
        return {self.m.geom(int(g)).name for c in self.d.contact if cube in (c.geom1,c.geom2) and c.efc_address>=0
                for g in (c.geom1,c.geom2) if g!=cube}

    def _post_process(self):
        self.sim.forward()
        d=self.d
        if d.warning.number.any() or not np.isfinite(np.r_[d.qpos,d.qvel,d.qacc]).all():
            raise RuntimeError('MuJoCo warning or nonfinite state')
        p=d.qpos[:3]
        extent=HALF*np.abs(d.body('red_cube').xmat.reshape(3,3)).sum(axis=1)
        touch=self.contacts()
        inside=bool(np.all(np.abs(p[:2]-BOX)+extent[:2]<INNER) and
                    p[2]-extent[2]>=FLOOR-.001 and p[2]+extent[2]<WALL and 'floor' in touch)
        released=bool(d.qpos[self.ids[-1]]>.75 and not any(n.startswith('robot0_') for n in touch))
        still=np.linalg.norm(d.qvel[:3])<.01 and np.linalg.norm(d.qvel[3:6])<.1
        self.streak=self.streak+1 if inside and released and still else 0
        self.flags=dict(inside=inside,released=released,stable=self.streak>=self.control_freq*.6)

    def _post_action(self,action):
        self._post_process()
        return MujocoEnv._post_action(self,action)

    def _eval_predicate(self,state):
        assert state[1:]==(['red_cube','box'] if state[0]=='inside' else ['red_cube'])
        return self.flags[state[0]]

register_problem(RoArm_Cube)

def environment():
    return ControlEnv(str(Path(__file__).with_name('task.bddl')),robots=['RoArmM3S'],
                      controller='JOINT_POSITION',control_freq=25,use_camera_obs=False,
                      has_offscreen_renderer=False,hard_reset=False)
