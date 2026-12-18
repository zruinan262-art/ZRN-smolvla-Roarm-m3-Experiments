"""计算球心到两指 STL 三角面的最小距离，单位 mm。无机器人通信。"""
from estimate import *
from scipy.optimize import brentq
class Surface:
 def __init__(self,tri):
  self.tri=tri
  self.center=tri.mean(axis=1)
  self.radius=np.max(np.linalg.norm(tri-self.center[:,None,:],axis=2),axis=1)
  self.tree=cKDTree(self.center)
  self.maxR=self.radius.max()
 def nearest(self,p):
  # 用三角形包围球筛除必不可能的最近点，再检查平面投影和每条边。
  dis,idx=self.tree.query(p)
  candidates=np.asarray(self.tree.query_ball_point(p,dis+self.maxR+1e-7))
  good=np.linalg.norm(self.center[candidates]-p,axis=1)-self.radius[candidates]<=dis+1e-7
  t=self.tri[candidates[good]]
  a,b,c=t.transpose(1,0,2)
  v=b-a;w=c-a
  dot=lambda s,t:np.einsum('ij,ij->i',s,t)
  n=np.cross(v,w);nn=dot(n,n);ok=nn>1e-17
  nn[~ok]=1
  alpha=dot(np.cross(p-a,w),n)/nn
  beta=dot(np.cross(v,p-a),n)/nn
  ok&=(alpha>=0)&(beta>=0)&(alpha+beta<=1)
  pt=a[ok]+alpha[ok,None]*v[ok]+beta[ok,None]*w[ok]
  edges=(t[:,[1,2,0]]-t).reshape(-1,3);o=t.reshape(-1,3)
  es=o+edges*np.clip(dot(p-o,edges)/np.maximum(dot(edges,edges),1e-16),0,1)[:,None]
  allp=np.vstack([pt,es])
  dist=np.linalg.norm(allp-p,axis=1)
  idx=dist.argmin()
  return dist[idx],allp[idx]
fixed=Surface(mesh[5])
moving=Surface(mesh[6])
def jaw(angle):return orig[6]@mat(Rotation.from_rotvec(axes[6]*angle).as_matrix(),0)
def dist(p,angle):
 m=jaw(angle)
 d,point=moving.nearest((p-m[:3,3])@m[:3,:3])
 return d,tf(point,m)
def pair(p,angle):
 return np.array([fixed.nearest(p)[0],dist(p,angle)[0]])
def contact(r,depth):
 p=np.array([brentq(lambda x:fixed.nearest([x,0,depth])[0]-r,-2.,20.),0,depth])
 angle=brentq(lambda a:dist(p,a)[0]-r,0,q[-1])
 u=fixed.nearest(p)[1]-p;v=dist(p,angle)[1]-p
 return p,angle,np.rad2deg(np.arccos(np.clip(np.dot(u,v)/r**2,-1,1)))
if __name__=='__main__':
 print('angle',np.rad2deg(q[5]),'links',len(mesh[5]),len(mesh[6]))
 for z in [103,106,108,110,112,115,117,119]:
  mid=brentq(lambda x:np.diff(pair([x,0,z],q[5]))[0],0,30)
  gap=pair([mid,0,z],q[5])
  p,a,opp=contact(18.,z)
  print('depth',z,'min table',round(18+z-verts[5][:,2].max(),1),'center/opening',round(mid,1),gap.round(1),'contact',p.round(2),np.rad2deg(a).round(1),'opposition',round(opp,1),'center_to_moving_at_open',round(dist(p,q[5])[0],1))
