"""M2-032/view32.py plus raster32.cpp, not a hardware calibration."""
from model import *
import cv2
from scipy.spatial.transform import Rotation
import json
XYZ=np.array([12.,-76.,8.])/1000
back=np.array([0.,-.076,-.112])
back/=np.linalg.norm(back)
right=np.array([1.,0.,0.])
up=np.cross(back,right)
R=np.column_stack([right,up,back])
OPTICAL=R @ np.diag([1,-1,-1])
F=1280/1.38
HF,VF=np.degrees(2*np.arctan(np.array([640,360])/F))

def attach(hand):
    ET.SubElement(hand,'camera',name='wrist',pos=vec(XYZ),xyaxes=vec(np.r_[right,up]),fovy=str(VF))

def prepare(m):
    m.vis.global_.offwidth=1280
    m.vis.global_.offheight=720
    m.vis.quality.offsamples=2
    m.vis.quality.shadowsize=1024
    renderer=mj.Renderer(m,720,1280)
    opt=mj.MjvOption()
    opt.geomgroup[3]=0
    def capture(d,cam='robot0_wrist'):
        renderer.update_scene(d,camera=cam,scene_option=opt)
        return renderer.render()
    return capture

def preprocess(rgb):
    image=np.zeros((256,256,3),np.uint8)
    image[56:200]=cv2.resize(rgb,(256,144),interpolation=cv2.INTER_AREA)
    return image
