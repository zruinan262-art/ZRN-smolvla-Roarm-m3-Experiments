import os
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(os.environ['ROARM_LAB']).expanduser().resolve()
ASSET=ROOT/'assets/roarm_m3'
OUT=ROOT/'outputs/ROARM_LIBERO_001'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.update(LIBGL_ALWAYS_SOFTWARE='1', XDG_CACHE_HOME=str(ROOT/'cache'),
                  LIBERO_CONFIG_PATH=str(ROOT/'config'), OPENBLAS_NUM_THREADS='1')
os.environ.setdefault('MUJOCO_GL','glx' if os.getenv('DISPLAY') else 'egl')
import mujoco as mj
import numpy as np
from PIL import Image
import subprocess
from contextlib import contextmanager

def vec(x):
    return ' '.join(map(str,x))

def compat():
    tree=ET.parse(ASSET/'roarm_m3.xml')
    root=tree.getroot()
    root.find('default').remove(root.find('default/position'))
    for act in root.find('actuator'):
        j=root.find(".//joint[@name='%s']"%act.get('joint'))
        kp=act.attrib.pop('kp')
        kv=act.attrib.pop('kv')
        act.tag='general'
        act.attrib.update(ctrllimited='true',forcelimited='true',ctrlrange=j.get('range'),
                          gainprm=kp,biastype='affine',biasprm=f'0 -{kp} -{kv}')
    tree.write(ASSET/'compat.xml')
    return root

@contextmanager
def movie(path):
    proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-s','640x480',
       '-pix_fmt','rgb24','-r','25','-i','-','-an','-c:v','libx264','-crf','17','-pix_fmt',
       'yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    try:
        yield lambda frame: proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('video encoding failed')

def camera(az,el,distance=.94,center=(.16,0,.19)):
    c=mj.MjvCamera()
    mj.mjv_defaultCamera(c)
    c.azimuth,c.elevation,c.distance=az,el,distance
    c.lookat[:]=center
    return c

def draw(m):
    m.vis.quality.offsamples=2
    m.vis.quality.shadowsize=1024
    renderer=mj.Renderer(m,480,640)
    opt=mj.MjvOption()
    opt.geomgroup[3]=0
    def render(d,cam):
        renderer.update_scene(d,camera=cam,scene_option=opt)
        return renderer.render()
    return render

if __name__=='__main__':
    compat()
    m=mj.MjModel.from_xml_path(str(ASSET/'compat.xml'))
    d=mj.MjData(m)
    mj.mj_resetDataKeyframe(m,d,0)
    mj.mj_forward(m,d)
    print(m.nq,d.site_xpos,d.body('link5').xmat,d.body('jaw').xmat)
    print(d.xpos)
