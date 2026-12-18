from locate import *
# 以可辨识的原厂底座、关节外端、夹指与桌面边缘作独立约束，比较两种基准。
def features():
 c=np.array([corner,[25,-40.8,0],[-45,-40.8,0],M[2][:3,3]-M[2][:3,2]*37,M[3][:3,3]-M[3][:3,2]*39,M[4][:3,3]-M[4][:3,2]*19,tf(np.array([-10,0,119.]),M[5]),tf(np.array([42,0,103.]),M[5])])
 # 圆轴、板角和指尖像素均取近似值。
 uv=np.float64([[81,492],[296,895],[187,921],[239,804],[232,419],[565,338],[789,241],[847,305]])
 return c,uv
def res(x):
 p,u=features()
 z=proj(p,x)-u
 f=world([[103,590],[189,940],[218,1053]],x)[:,0]+45
 g=world([[376,416],[565,374],[663,346]],x)[:,1]-380
 return np.r_[z.ravel()/np.repeat([5,12,12,10,10,10,9,9],2),f/6,g/8]
def sphere(x,uv,d):
 # 球的切线视角决定尺度，不能简单用桌面平面上的椭圆代替球径。
 unit=lambda a:a/np.linalg.norm(a,axis=-1,keepdims=True)
 ray=lambda p:unit(np.c_[cv2.undistortPointsIter(np.float64(p).reshape(-1,1,2),K,D,None,None,(3,40,1e-9)).reshape(-1,2),np.ones(len(p))])
 t=np.arange(0,2*pi,pi/12)
 edge=np.array(uv)+.5*d*np.c_[np.cos(t),np.sin(t)]
 sina=np.median(np.linalg.norm(np.cross(ray([uv]),ray(edge)),axis=1))
 r=18.
 for i in range(6):
  z=world([uv],x,r)[0]
  r=np.linalg.norm(Rotation.from_rotvec(x[:3]).as_matrix()@z+x[3:])*sina
 return z
x2=least_squares(res,x).x
if __name__=='__main__':
 for z in (x,x2):
  print('fit',res(z).round(2))
  print('keypoints',proj(features()[0],z).round())
  report(z)
  print('ball',sphere(z,[587,749],58))
 view(x2,'hand.jpg')
