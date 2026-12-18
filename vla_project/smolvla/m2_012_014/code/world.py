from audit import *
import camera_mock as c
import cv2,sys,base64,time
from functools import lru_cache
# Local fix for numpy 1.21 multi-axis indexing of a list of triangles
def box(center,dimensions):
 pts=np.array([[i,j,k] for k in (-1,1) for j in (-1,1) for i in (-1,1)])*dimensions/2+center
 tri=[]
 for i,j,k,l in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]:
  tri.extend([[i,j,k],[i,k,l]])
 return pts[np.asarray(tri)]
c.box=box
c.reference_ball=lambda: np.array([9.,9.,9.])
U=Path('../M2-014')
balls=np.array([[.21,.003,.022],[.223,.116,.022],[.216,-.064,.022]])
baskets=np.array([[.384,.092,0],[.374,-.072,0]])
def models():
 meshes=[c.load_triangles(x) for x in c.NODES]
 colors=[[82,64,42,24],[104,83,57,36],[147,111,61,36],[99,79,54,30],[167,119,42,48],[92,65,44,40],[92,170,240,47]]
 for pos,col in zip(balls,[[28,35,232,88],[81,169,14,55],[239,124,21,66]]):
  meshes.append(c.sphere()+pos);colors.append(col)
 for pos in baskets:
  rim=[]
  for side in (-1,1):
   for shift,dim in [([.057*side,0,.025],[.005,.136,.05]),([0,.066*side,.025],[.116,.005,.05])]:
    rim.append(box(pos+shift,np.array(dim)))
  meshes.extend([np.vstack(rim),box(pos+[0,0,.002],np.array([.115,.136,.004]))]);colors.extend([[253,252,251,18],[217,211,190,5]])
 return meshes,colors
class View(c.SimulatorCamera):
 def __init__(self,n=560,top=False):
  c.CAMERA[:]=[.105,0,.13, .28,-1,.72,.90] if not top else [.21,.018,.06,.015,-.12,1,.67]
  super().__init__(n)
  meshes,colors=models()
  self.colors=np.ascontiguousarray(colors,np.float64)
  self.models=np.array([np.eye(4)]*len(meshes))
  self.mesh=np.ascontiguousarray(np.vstack([np.column_stack([m.reshape(-1,9),np.full(len(m),i)]) for i,m in enumerate(meshes)]),np.float32)
  self.table[:]=np.uint8(np.clip(self.table.astype(float)*[.66,.81,.87],0,255))
  self.eye=c.CAMERA[3:6]/np.linalg.norm(c.CAMERA[3:6]);right=np.cross([0.,0.,1.],self.eye);right/=np.linalg.norm(right)
  self.pr=np.stack([right,-np.cross(self.eye,right)],1)*n/c.CAMERA[6];self.org=c.CAMERA[:3].copy()
 def project(self,p):return ((np.array(p)-self.org)@self.pr+self.n/2).astype(np.int32)
 def frame14(self,q,i):
  return super().frame(q,[0,0,0],i)
def scene():
 meshes,colors=models()
 obj=dict(names=c.NODES,balls=balls.tolist(),baskets=baskets.tolist(),palette=[row[2::-1] for row in colors],reference='ABC pick / release approximate, E layout; static objects. URDF reference TCP, no contact.',sha=sha(c.URDF),mesh=[base64.b64encode(np.ascontiguousarray(m,dtype='<f4').tobytes()).decode() for m in meshes])
 (U/'scene.js').write_text('const scene='+json.dumps(obj)+';')
def loop():
 v=View(320,True)
 for k,s in enumerate(sys.stdin,int(sys.argv[2]) if len(sys.argv)>2 else 0):
  q=json.loads(s)
  if not q:break
  rgb=v.frame14(q,k)
  im=np.zeros((256,256,3),np.uint8);im[26:230]=cv2.resize(rgb[32:288],(256,204),interpolation=cv2.INTER_AREA)
  cv2.imwrite(str(U/'visual'/f'sim{k:03}.png'),im)
  print(json.dumps(dict(i=k,tcp=c.tcp(q).tolist())),flush=True)
if __name__=='__main__':
 if 'loop' in sys.argv:loop()
 else:
  scene();v=View()
  e='EP-000038';r=lines(R/e/'sync.jsonl')
  for j in [0,269,313]:cv2.imwrite('visual/test%d.jpg'%j,v.frame14(r[j]['state']['q'],j))
