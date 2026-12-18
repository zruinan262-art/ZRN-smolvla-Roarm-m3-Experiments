from estimate import *
# 使用桌面左前角、前沿、左沿及机械臂特征点，估计仅用于诊断的相机位姿。
img=cv2.imread('roi.jpg')
corner=np.array([-45.,380,0])
xyz=np.array([corner,M[2][:3,3],M[3][:3,3],M[4][:3,3],M[7][:3,3],M[0][:3,3]])
uv=np.float64([[81,492],[230,796],[228,421],[555,337],[830,316],[234,858]])
vtx=np.vstack([tf(v,m) for v,m in zip(verts,M)])
def proj(p,x):
 return cv2.projectPoints(np.float64(p),x[:3],x[3:],K,D)[0].reshape(-1,2)
def world(pts,x,z=0):
 ray=cv2.undistortPointsIter(np.float64(pts).reshape(-1,1,2),K,D,None,None,(3,40,1e-9)).reshape(-1,2)
 R=Rotation.from_rotvec(x[:3]).as_matrix()
 origin=-R.T@x[3:]; ray=np.c_[ray,np.ones(len(ray))]@R
 return origin+ray*((z-origin[2])/ray[:,2:])
def residual(x):
 e=proj(xyz,x)-uv
 f=world([[103,590],[189,940],[218,1053]],x)[:,0]+45
 g=world([[376,416],[565,374],[663,346]],x)[:,1]-380
 return np.r_[e.ravel()/np.repeat([4,20,20,25,20,18],2),f/5,g/10]
R=Rotation.from_euler('zyx',[.28,0,2.45]).as_rotvec()
x0=np.r_[R,0,250,1450]
def view(x,name):
 a=img.copy()
 for v,m in zip(verts,M):
  px=proj(tf(v,m),x).round().astype(int)
  cv2.polylines(a,[cv2.convexHull(px)],True,(0,220,255),1)
 for p in proj(xyz,x):cv2.circle(a,p.round().astype(int),4,(0,255,0),-1)
 cv2.imwrite(name,cv2.resize(a,(760,737)))
def report(x):
 print('pose', x.round(3),'err',residual(x).round(2))
 print('ball',world([[587,750]],x,20).round(1))
 for pts in [[[693,458],[767,431],[862,548],[780,583]],[[854,685],[930,649],[1013,799],[940,847]]]:
  b=world(pts,x,60)
  print('basket',b.mean(0).round(1),np.linalg.norm(b-np.roll(b,1,0),axis=1).round(1))
x=least_squares(residual,x0).x
if __name__=='__main__':report(x);view(x,'fit.jpg')
