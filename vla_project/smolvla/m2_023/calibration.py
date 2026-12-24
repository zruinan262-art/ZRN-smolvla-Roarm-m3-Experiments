"""T_AB 将 B 坐标转到 A。单位 m，原始未裁剪像素。"""
import cv2,numpy as np,json
from pathlib import Path
from m3s.camera.cam001_7.target import OBJECT,corners
from numpy.linalg import inv
def T(R,t):
 a=np.eye(4);a[:3,:3]=R;a[:3,3]=np.ravel(t);return a
def rot(v):return cv2.Rodrigues(np.array(v,float))[0]
def detect(path):
 a=cv2.imread(str(path),0);pts=corners(a)
 if pts is None:raise ValueError('角点未检出')
 return pts,a.shape[::-1]
def intrinsic(points,size):
 rms,K,D,*_=cv2.calibrateCamera([OBJECT.astype('f')]*len(points),[np.float32(p) for p in points],size,None,None)
 return K,D,rms
def pose(pts,K,D):
 ok,r,t=cv2.solvePnP(OBJECT,np.asarray(pts),K,D)
 if not ok or t[2,0]<=0:raise ValueError('棋盘位姿')
 return T(rot(r),t)
def project(M,K,D):return cv2.projectPoints(OBJECT,rot(M[:3,:3]),M[:3,3],K,D)[0].reshape(-1,2)
def fit(base_board,front_pts,F,base_gripper,wrist_pts,W):
 # 板固定，已知基座到板的实测变换。不同姿态下 T_front_wrist 必须重新计算。
 base_front=base_board@inv(pose(front_pts,*F))
 board=[pose(p,*W) for p in wrist_pts]
 args=[x for seq in [base_gripper,board] for x in ([m[:3,:3] for m in seq],[m[:3,3] for m in seq])]
 G=T(*cv2.calibrateHandEye(*args,method=cv2.CALIB_HAND_EYE_PARK))
 return base_front,G
def relative(base_front,base_gripper,gripper_wrist):
 return inv(base_front)@base_gripper@gripper_wrist
if __name__=='__main__':
 rng=np.random.default_rng(23)
 def chess():return T(rot(rng.uniform(-.45,.45,3)),[-.08+rng.uniform(-.05,.05),-.05+rng.uniform(-.045,.045),rng.uniform(.45,.7)])
 models=[];scores=[]
 for f in [810.,740.]:
  gt=(np.array([[f,0,640],[0,f+5,360],[0,0,1.]]),np.array([-.08,.02,.001,0.,0.]))
  pts=[project(chess(),*gt)+rng.normal(0,.04,(54,2)) for _ in range(25)]
  k,d,r=intrinsic(pts[:20],(1280,720));models.append((k,d))
  scores.append([r,np.sqrt(np.mean([np.sum((project(pose(p,k,d),k,d)-p)**2,1) for p in pts[20:]]))])
  assert cv2.undistort(np.zeros((720,1280),np.uint8),k,d).shape==(720,1280)
 F,W=models;B=T(rot([.1,.2,.05]),[.2,0,0]);G=T(rot([.15,-.1,.05]),[.04,.01,.05])
 front=project(chess(),*F);poses=[chess() for _ in range(21)]
 bg=[B@inv(p)@inv(G) for p in poses];pixels=[project(p,*W)+rng.normal(0,.04,(54,2)) for p in poses]
 bf,gw=fit(B,front,F,bg[:16],pixels[:16],W)
 errors=[]
 for m,p in zip(bg[16:],pixels[16:]):
  predicted=project(relative(bf,m,gw)@pose(p,*W),*F)
  errors.append(float(np.sqrt(np.mean(np.sum((predicted-front)**2,1)))))
 assert max(errors)<2 and np.linalg.norm(gw[:3,3]-G[:3,3])<.003
 Path('calibration.json').write_text(json.dumps(dict(kind='SYNTHETIC',opencv=cv2.__version__,train_holdout_px=scores,cross_px=errors,handeye_translation_mm=1000*np.linalg.norm(gw[:3,3]-G[:3,3]))))
