from fk29 import *
from scipy.stats import spearmanr
layout=read('design.json')['scenes']
def med(x):return float(np.median(x))
def quant(x):return np.percentile(x,[0,25,50,75,100]).round(4).tolist()
def corr(x,y):
 return round(float(spearmanr(x,y)[0]),4) if np.ptp(x) and np.ptp(y) else None
def hullwidth(q):
 m=matrices(q);r=np.linalg.inv(m[5])@m[6]
 bounds=[]
 for k,p in mesh[-2:]:
  h=ConvexHull(p if k==5 else p@r[:3,:3].T+r[:3,3]).equations
  b=-h[:,1:]@[-.012,.09,1]
  pos=h[:,0]>1e-10;neg=h[:,0]<-1e-10
  lo=(b[neg]/h[neg,0]).max();hi=(b[pos]/h[pos,0]).min()
  if lo>hi or np.any(b[~(pos|neg)]<-1e-9):return None
  bounds.append([lo,hi])
 return (bounds[1][0]-bounds[0][1])*1000
def series(d):
 a=fk(d);ep=d['ep'];i,k,l,h=key(d);g=d['layout'][:2];p=np.array(layout[g]);r=a['ref'];ok=a['ok'];z=a['feet'][:,:,2]
 xyz=a['tcp'];mid=a['mid'];f=xyz-a['fw'];q=r[k];t=xyz[k];R=matrices(q)
 dx=f[ok]-np.array([0,0,123.059]);tilt=np.degrees(np.arccos(np.clip(-a['axis'][k,2],-1,1)))
 # 对固定指和活动指单独计算碰撞支撑，凸包与顶点在任意方向的最小投影相同。
 hullz=[];hgap={};reach=np.linalg.norm(xyz[:,:2],axis=1)
 for j,u in enumerate(r):
  m=matrices(u)
  hullz.append(1000*np.array([(pts@m[n,2,:3]).min()+m[n,2,3] for n,pts in mesh[-2:]]))
  if u[-1] not in hgap:hgap[u[-1]]=hullwidth(u)
 assert np.allclose(hullz,z)
 widths=np.array([hgap[u[-1]] for u in r],float);valid=np.isfinite(widths)&np.isfinite(a['width'][:,1])&ok
 np.savez_compressed('fk/'+ep+'-derived',target_mm=p,hullGap90_mm=widths,tcpMinusInitial_mm=xyz-p,midMinusInitial_mm=mid-p,stlMinus44_mm=a['width']-44,reach_mm=reach,fwResidual_mm=f-[0,0,123.059])
 phase=(np.arange(len(ok))>=i)&(np.arange(len(ok))<=k)&ok
 # 中心差分取 ±1°，长度参数沿已有连杆坐标增减 1 mm；仅诊断，不回写模型。
 sens={}
 for n in range(6):
  vals=[]
  for sign in [-1,1]:
   u=q.copy();u[n]+=sign*np.pi/180
   vals.append([*lowpos(matrices(u))[:,2],*np.array(jaw(u)[0])*1000,gap(u[-1])[1]])
  sens[f'J{n+1} 零点 ±1°']=np.diff(vals,axis=0)[0]/2
 for n,ax,name in [(3,0,'大臂长度'),(4,1,'前臂长度')]:
  v=R[n-1,:3,ax]*(1 if ax==0 else -1);sens[name+' ±1 mm']=np.r_[v[2],v[2],v,0]
 sens['肩轴高度 +3.001 mm']=np.array([3.001,3.001,0,0,3.001,0])
 sens['基座承重面 ±1 mm']=np.array([1,1,0,0,1,0])
 sens['球心高度 ±1 mm']=np.array([0,0,0,0,-1,0])
 sens['球直径 ±2 mm（相切）']=np.array([0,0,0,0,-1,-2])
 sens['固定指端垫厚 ±1 mm']=np.r_[R[5,2,2],0,R[5,:3,2]*.5,0]
 sens['活动指端垫厚 ±1 mm']=np.r_[0,R[6,2,0],R[6,:3,0]*.5,0]
 sens['两内面各加 1 mm']=np.array([0,0,0,0,0,-2])
 sens['凸包替代 STL']=np.array([0,0,0,0,0,widths[k]-a['width'][k,1]])
 sens['夹持参考改为 TCP']=np.r_[0,0,t-mid[k],0]
 time=a['ns'][ok]/1e9;dt=np.diff(time)*1000
 ids=np.flatnonzero(ok);dtp=np.linalg.norm(np.diff(xyz[ok],axis=0),axis=1)
 j=int(ids[z[ok,0].argmin()])
 return dict(ep=ep,split=d['split'],group=g,slots=len(r),valid=ok.sum(),paired=a['paired'].sum(),event=key(d),time=a['time'][k],fixed=z[k,0],moving=z[k,1],minFixed=z[ok,0].min(),minMoving=z[ok,1].min(),lowSlot=j,lowXYZ=a['feet'][j,0],below=(z[ok,0]<0).sum(),closeMin=z[phase,0].min(),closedUnder=(z[phase,0]<0).sum(),closeValid=phase.sum(),j6=np.degrees(q[-1]),q_deg=np.degrees(q),width=a['width'][k,1] if np.isfinite(a['width'][k,1]) else None,hull=hgap[q[-1]],widthValid=valid.sum(),reach=reach[k],tilt=tilt,tcp=t,mid=mid[k],offset=t-p,midOffset=mid[k]-p,tcpDist=np.linalg.norm(t-p),centerDist=np.linalg.norm(mid[k]-p),tcpRise=xyz[k:l+1,2][ok[k:l+1]].max()-t[2],fwOffset=np.median(f[ok],axis=0),fwResidual=np.median(dx,axis=0),dt=quant(dt),step_mm=quant(dtp),sensitivity={name:[None if not np.isfinite(x) else x for x in ar] for name,ar in sens.items()})
if __name__=='__main__':
 with Pool(5) as pool:res=pool.map(series,meta)
 save('geometry.json',res)
 stats={}
 for group in ['全部','左侧','中央','右侧','train','validation','test']:
  v=[d for d in res if group in ['全部',d['group'],d['split']]]
  stats[group]={k:quant([r[k] for r in v if r[k]!=None]) for k in ['fixed','moving','minFixed','minMoving','closeMin','j6','width','reach','tilt','tcpDist','centerDist','tcpRise']}
 sens=[]
 for name in res[0]['sensitivity']:
  arr=np.array([r['sensitivity'][name] for r in res],float)
  a=np.column_stack([arr[:,:2],np.linalg.norm(arr[:,2:5],axis=1),arr[:,5]])
  sens.append(dict(name=name,values=[None if not np.isfinite(x).any() else med(abs(x[np.isfinite(x)])) for x in a.T],signed=[None if not np.isfinite(x).any() else med(x[np.isfinite(x)]) for x in a.T]))
 sens.sort(key=lambda v:-max(x or 0 for x in v['values']))
 names=['J'+str(i+1) for i in range(6)]+['伸展半径','腕部倾角','横向位置']
 X=np.array([[*r['q_deg'],r['reach'],r['tilt'],r['tcp'][1]] for r in res])
 co={name:[corr(x,[v[k] for v in res]) for k in ['fixed','minFixed','moving','centerDist']] for name,x in zip(names,X.T)}
 # 最低点位置和姿态需同槽比较
 lo=[]
 for d,v in zip(meta,res):
  a=fk(d);j=v['lowSlot'];lo.append([*a['ref'][j],np.linalg.norm(a['tcp'][j,:2]),np.arccos(-a['axis'][j,2]),a['tcp'][j,1]])
 for name,x in zip(names,np.array(lo).T):co[name][1]=corr(x,[v['minFixed'] for v in res])
 save('sensitivity.json',dict(groups=stats,sensitivity=sens,spearman=co))
 print(stats['全部'],co,sens[:4],flush=True)
