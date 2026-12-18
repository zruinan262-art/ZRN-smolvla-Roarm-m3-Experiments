from pathlib import Path
import json, yaml, numpy as np,cv2,xml.etree.ElementTree as ET
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from math import pi
# 只处理保存的相机和六轴文件，长度统一为毫米。
cal=yaml.safe_load(Path('/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7/1080p/capture.AoD5jS/results/pinhole.yaml').read_text())
K=np.array(cal['camera_matrix']); K[:2,2]-=[800,4]
D=np.array(cal['distortion_coefficients'])
q=np.array(json.loads(Path('../M3S-002.1-J5-006/feedback.jsonl').read_text().splitlines()[-1])['positions_rad'])
q[-1]=pi-q[-1]
robot=ET.parse('roarm_m3.urdf')
joints=robot.findall('joint')
def vec(el,key):return np.fromstring(el.attrib[key],sep=' ')
def mat(r,t):
 m=np.eye(4);m[:3,:3]=r;m[:3,3]=t;return m
orig=[mat(Rotation.from_euler('xyz',vec(j.find('origin'),'rpy')).as_matrix(),vec(j.find('origin'),'xyz')*1000) for j in joints]
orig[0][2,3]=71.1
axes=[vec(j.find('axis'),'xyz') for j in joints]
def fk(a):
 out=[orig[0]]
 for i,v in enumerate(a,1):
  out.append(out[-1]@orig[i]@mat(Rotation.from_rotvec(axes[i]*v).as_matrix(),0))
 return out+[out[5]@orig[7]]
def tf(p,m):return p@m[:3,:3].T+m[:3,3]
def stl(name):
 file=Path('/home/robotuser/roarm_ws/src/roarm_main/roarm_description/meshes/roarm_m3')/(name+'.stl')
 return np.fromfile(file,dtype=[('normal','3f'),('p','(3,3)f'),('att','u2')],offset=84)['p'].astype(float)
mesh=[stl(j.find('child').attrib['link']) for j in joints[:-1]]
M=fk(q)
verts=[np.unique(t.reshape(-1,3),axis=0) for t in mesh]
if __name__=='__main__':
 for t,m in zip(verts,M):
  print(len(t),m[:3,3].round(2),t.min(0).round(1),t.max(0).round(1))
 print('tcp',M[-1])
 for v,m in zip(verts[5:],M[5:]):
  a=tf(v,np.linalg.inv(M[5])@m)
  for i in range(50,151,10):
   b=a[(a[:,2]>=i)&(a[:,2]<i+10)]
   if len(b):print(i,b.min(0).round(1),b.max(0).round(1))
