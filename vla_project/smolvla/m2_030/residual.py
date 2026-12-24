from params import *
from active_candidate import activate
from geometry import independent,support
from scipy.stats import spearmanr
from scipy.spatial import ConvexHull
activate()
# 用当前世界变换替换旧独立解析器的两段平移
s=inspect.getsource(independent).replace('c.SUPPORT*1000','74.1').replace('  x=m[par]',"  if name=='link2':M[2,3]=61.9\n  x=m[par]")
import geometry
exec(s,vars(geometry))
out=Path('residual')
def hull(p):return p[ConvexHull(p).vertices]
f,h=hull(fixed),hull(mov)
def calc(q,tip=False):
 m=geometry.independent(q);g,b=m['link5'],m['gripper_link']
 assert np.allclose(g[0,:3],matrices(q[0])[5,:3]*np.array([1,1,1,1000]))
 F=support(f,g);M=support(h,b);T=m['hand_tcp'][:,:3,3]
 C=(g[:,:3]@[-10.78,-.51,118,1]+b[:,:3]@[65,-5.2,-19,1])/2
 if tip:
  delta=(64-(z1-pivot[2]))*g[:,:3,2];F+=delta;C+=delta/2
 return np.c_[F[:,2],M[:,2],T,C]
rows=[];events=[]
for d in meta:
 ep=d['ep'];a=np.load('fk/'+ep+'.npz');ok=a['ok'].astype(bool);q=a['ref'][ok]
 i,k,l,_=key(d);idx=np.flatnonzero(ok);j=np.searchsorted(idx,k,side='right')-1
 r=calc(q);p=r[:,0].argmin()
 assert np.max(abs(r[:,0]-a['feet'][ok,0,2]-12.941))<1e-5
 events.append(dict(ep=ep,split=d['split'],minslot=idx[p],close_start=i,close_end=k,min_z=r[p,0],close_z=r[j,0],reach=np.linalg.norm(r[j,2:4]),**{f'J{n+1}':v for n,v in enumerate(q[j])}))
 for axis,deg in [(0,0),(6,0)]+[(n,x*t) for n in [1,2,3] for x in [.25,.5,1,1.5,2] for t in [-1,1]]:
  y=q.copy()
  if axis<6:y[:,axis]+=np.radians(deg)
  v=calc(y,axis==6);delta=v-r
  rows.append(dict(ep=ep,case='pivot64' if axis==6 else 'J'+str(axis+1) if axis else 'C',deg=deg,min_fixed=v[:,0].min(),min_moving=v[:,1].min(),below=int((v[:,:2].min(1)<0).sum()),margin=int((v[:,:2].min(1)<.1).sum()),close_z=v[j,0],**dict(zip(['dF','dM','dTX','dTY','dTZ','dCX','dCY','dCZ'],delta[j]))))
for k in ['reach']+['J'+str(i) for i in range(1,7)]:print(k,spearmanr([e[k] for e in events],[e['close_z'] for e in events])[0])
for a in ['J2','J3','J4','pivot64']:print(a,np.median([r['dF'] for r in rows if r['case']==a and r['deg'] in (0,1)]))
for n,b in [('sensitivity',rows),('events',events)]:
 with open(out/(n+'.csv'),'w') as fp:
  w=csv.DictWriter(fp,fieldnames=b[0]);w.writeheader();w.writerows(b)
print('width')
with open(out/'width.csv','w') as fp:
 w=csv.writer(fp);w.writerow(['deg','z80','z90','z100','z110'])
 for ang in list(range(0,98,2))+[97.822265625]:w.writerow(width(ang))
