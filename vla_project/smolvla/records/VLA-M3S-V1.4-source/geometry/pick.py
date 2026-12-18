"""原厂结构离线抓取基线。使用模型弧度和桌面毫米。不生成控制报文。"""
from gap import *
limits=np.array([[float(j.find('limit').attrib[name]) for name in ('lower','upper')] for j in joints[1:7]])
# 以两个投影的中点构造假设，供比较，尚未验证。
center=np.array([204.,22.,18.])
basket=np.array([390.,126.,125.])
radius=18.
depth=110.
local,closed,opposition=contact(radius,depth)
def solve(target,angle,roll=0.,grip=q[5],local=local):
 # 指尖向下为 90 度。J2、J3、J4 的和决定手腕俯仰。
 t=np.deg2rad(angle)
 def fn(j):
  u=np.r_[j,roll,grip]
  return np.r_[tf(local,fk(u)[5])-target,(sum(j[1:])-pi/2-t)*100]
 r=least_squares(fn,[np.arctan2(target[1],target[0]),.15,2.,.85],bounds=limits[:4].T)
 return np.r_[r.x,roll,grip],np.linalg.norm(r.fun)
def pose(*args,**kw):
 a,e=solve(*args,**kw)
 if e>.01:raise ValueError((args,e))
 return a
def low(u):
 m=fk(u)
 return min(np.min(v@m[i][2,:3]+m[i][2,3]) for i,v in enumerate(verts) if i>=2)
if __name__=='__main__':
 print('local',local,'contact',np.rad2deg(closed))
 for dest in [center,center+[0,0,80],center+[0,0,130],basket]:
  for angle in [90,80,70,60,50,40]:
   u,e=solve(dest,angle)
   print(dest.round(),angle,'err',round(e,1),'deg',np.rad2deg(u).round(1),'min',round(low(u),2))
