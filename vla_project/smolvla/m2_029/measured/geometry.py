"""单独解析 URDF，逐槽用全量 STL 顶点核对最小值。无实测 XY 时不计算实物球心距离。"""
from params import *
from scipy.spatial.transform import Rotation
from scipy.stats import spearmanr
def xyz(el,k):return np.fromstring(el.get(k),sep=' ')
def independent(q):
 m={'world':np.tile(np.eye(4),(len(q),1,1))};j=0
 for edge in c.TREE.findall('joint'):
  name=edge.find('child').get('link');par=edge.find('parent').get('link')
  orig=edge.find('origin');M=np.eye(4);M[:3,:3]=Rotation.from_euler('xyz',xyz(orig,'rpy')).as_matrix()
  M[:3,3]=xyz(orig,'xyz')*1000
  if name=='base_link':M[2,3]=c.SUPPORT*1000
  x=m[par]@M
  if edge.get('type')=='revolute':
   x[:,:3,:3]=x[:,:3,:3]@Rotation.from_rotvec(q[:,j,None]*xyz(edge.find('axis'),'xyz')).as_matrix();j+=1
  m[name]=x
 assert j==6
 return m
def support(p,m):
 zz=m[:,2,:3]@p.T
 pts=p[zz.argmin(1)]
 return (m[:,:3,:3]@pts[:,:,None])[:,:,0]+m[:,:3,3]
def series(d):
 ep=d['ep'];a=fk(d);ix=np.flatnonzero(a['ok']);q=a['ref'][ix];m=independent(q)
 g=m['link5'];b=m['gripper_link'];tcp=m['hand_tcp'][:,:3,3]
 F=support(fixed,g);M=support(mov,b)
 err=np.max(np.abs(np.column_stack([F[:,2],M[:,2],tcp])-np.column_stack([a['feet'][ix,:,2],a['tcp'][ix]])))
 assert err<1e-6
 j2=m['link2'][:,:3,3];wrist=m['link4'][:,:3,3];pivotWorld=b[:,:3,3]
 assert abs(j2[:,2]-H0).max()<1e-6
 # TEST-5。示例固件计算肩轴原点下的 XYZ，另验方向、轴序、角度刻度。
 B,S,E,T,R,G=q.T
 r=0;z=0
 for length,off,ang in [(236.82,30,S),(144.49,0,S+E),(171.67,13.69,S+E+T)]:
  r+=length*np.sin(ang)+off*np.cos(ang);z+=length*np.cos(ang)-off*np.sin(ang)
 fw=np.c_[r*np.cos(B),r*np.sin(B),z];fwerr=np.linalg.norm(fw-a['fw'][ix],axis=1)
 # TEST-4。转轴到最前端按纵向投影 64 mm 核查，不给整块实体平移或变形。
 tipdelta=(64-(z1-pivot[2]))*g[:,:3,2]
 tip64=F+tipdelta
 refmove=(np.linalg.norm(tcp-a['mid'][ix],axis=1))
 # 与转到世界后的局部 AABB 8 角最低值比较。保护器并非使用此盒子直接拦截。
 box=np.array(np.meshgrid(*zip(fixed.min(0),fixed.max(0)))).reshape(3,-1).T
 gapbox=F[:,2]-support(box,g)[:,2]
 assert gapbox.min()>-1e-6
 shape3=support(shape(3)[-2][1]*1000,g)
 inside=(F[:,0]>=-45)&(F[:,0]<=520)&(F[:,1]>=-420)&(F[:,1]<=380)
 i,k,l,h=key(d);closed=(ix>=i)&(ix<=k);end=np.where(ix==k)[0][0]
 assert np.max(np.abs(F[:,2]-shape3[:,2]))<.14
 # 中心差分仅作为小角度局部灵敏度，不拟合。
 jac=[]
 for j in range(6):
  v=np.zeros(6);v[j]=np.pi/180
  zs=[support(fixed,independent(q+sg*v)['link5'])[:,2] for sg in [-1,1]]
  jac.append((zs[1]-zs[0])/2)
 tilt=np.degrees(np.arccos(np.clip(-g[:,2,2],-1,1)))
 out=dict(ep=ep,group=d['layout'][:2],frames=len(ix),xml_error_mm=err,firmware_error_mm=fwerr.max(),box_over_mm=gapbox.max(),box_med_mm=np.median(gapbox),max_tick_deviation_rad=abs(q-np.round(q*2048/np.pi)*np.pi/2048).max(),close_tip64_dz=tipdelta[end,2],close_tcp_mid=refmove[end],close_axis_deg=tilt[end],close_j2_deg=np.degrees(S[end]),close_reach_mm=np.linalg.norm(tcp[end,:2]),outside_when_negative=int(((~inside)&(F[:,2]<0)).sum()),derivatives=np.array(jac)[:,end])
 np.savez_compressed(root/'frames'/(ep+'.npz'),slots=ix,ns=a['ns'][ix],time=a['time'][ix],q=q,fixed=F,moving=M,shape3=shape3,tcp=tcp,mid=a['mid'][ix],closed=closed,shoulder=j2,wrist=wrist,pivot=pivotWorld,tip64=tip64,boxError=gapbox,fw=fw,tilt=tilt,jac=np.array(jac).T,end=end)
 print(ep,round(err,8),round(fwerr.max(),7),flush=True)
 return out
if __name__=='__main__':
 with Pool(4) as pool:save(root/'check.json',pool.map(series,meta))
