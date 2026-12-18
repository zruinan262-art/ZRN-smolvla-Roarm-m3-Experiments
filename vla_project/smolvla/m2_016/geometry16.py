from sim16 import *
from gallery import pose
def path(name):
 if name=='first':
  a=read(U/'sim-full.json')['rows'];q=[a[0]['q']]+[q for row in a for q in row['pred'][:2]]
  return [dict(q=x,pos=balls.tolist(),diagnostics={},raw=x) for x in q]
 rows=read(S/(name+'.json'))['rows']
 return [dict(q=rows[0]['q'],pos=rows[0]['pos'],diagnostics={},raw=rows[0]['q'])]+[v for r in rows for v in r['steps']]
def jaw(q):
 m=matrices(q)
 a=m[5,:3]@[-.01078,-.00051,.118,1];b=m[6,:3]@[.065,-.0052,-.019,1]
 return (a+b)*.5,np.linalg.norm(a-b)
def summary(name):
 a=path(name);phys=name.startswith('bullet');t=(int(name[-2:])-1 if phys else 0);i=t//2
 pos=np.array([v['pos'] for v in a]);q=np.array([v['q'] for v in a]);raw=np.array([v['raw'] for v in a])
 tcp=np.array([c.tcp(x) for x in q]);center,gap=map(np.array,zip(*map(jaw,q)))
 gap*=1000;dist=np.linalg.norm(tcp[:,None]-pos,axis=2)*1000;target=dist[:,i];j=int(target.argmin())
 jawdist=np.linalg.norm(center-pos[:,i],axis=1)*1000;rejected=np.array([v['diagnostics'].get('block',0) for v in a])
 def series(k):return np.array([v['diagnostics'].get(k,[0]*3) for v in a])
 ct=series('contacts');dep=series('depth_mm');both=series('bilateral');height=series('min_z');height[0]=.022 if height.dtype.kind=='f' else 0
 low=[];nearest=[];points=hulls()[2:]
 for x,p in zip(q,pos):
  m=matrices(x);z=1;delta=np.full(3,1.)
  for k,h in points:
   w=(h@m[k,:3,:3].T)+m[k,:3,3];z=min(z,w[:,2].min())
   for l,v in enumerate(p):
    if np.max(np.maximum(w.min(0)-v,v-w.max(0)))<.026:
     delta[l]=min(delta[l],np.sqrt(np.min(np.sum((w-v)**2,1))))
  low.append(z*1000);nearest.append(delta*1000)
 low=np.array(low);nearest=np.array(nearest)
 valid=(low>=-.15)&(np.min(nearest,1)>=21.5)&(dep.max(1)<=.5)&(q>=lim[:,0]).all(1)&(q<=lim[:,1]).all(1)&(rejected==0)
 if phys:valid&=(height.min(1)>=.0215)
 def first(m):return int(np.where(m)[0][0])/5 if np.any(m) else None
 def times(m):return [first(m),int(m.sum())]
 attached=(both[:,i]>=12)&valid
 sustained=np.convolve(attached.astype(int),np.ones(3),'full')[:len(a)]>=3
 raised=sustained&(pos[:,i,2]>.042)
 box=(np.abs(pos[:,i,:2]-baskets[t%2,:2])<[.032,.041]).all(1)
 carried=raised&box
 placed=bool(carried.any() and box[-5:].all() and (ct[-5:,i]==0).all() and np.all(abs(pos[-5:,i,2]-.026)<.001))
 decline=np.r_[False,np.diff(np.degrees(q[:,5]))<-3]
 result=dict(name=name,initial=target[0],minimum=target[j],at=j/5,near50=first(target<50),near_j6=float(np.degrees(q[j,5])),jaw_center_at_min=jawdist[j],tip_span_at_min=gap[j],closest_jaw_center=jawdist.min(),nearest_color=['红','绿','蓝'][dist.min(0).argmin()],by_color=dist.min(0).tolist(),valid_min=target[valid].min() if valid.any() else None,valid_at=int(np.argmin(np.where(valid,target,np.inf)))/5 if valid.any() else None,first_close=first(decline),near_close=first(decline&(target<50)),first_narrow=first((gap<44)&(target<50)),table=times(low<-.15),table_low=low.min(),sphere=times(nearest[:,i]<22),any_sphere=times(nearest.min(1)<22),solver_depth=dep.max(0).tolist(),first_ball_table_error=first(height.min(1)<.0215) if phys else None,blocked=[int(((rejected&f)>0).sum()) for f in [1,2,4]],max_step_deg=float(np.abs(np.diff(np.degrees(q),axis=0)).max()),raw_difference_deg=float(np.abs(np.degrees(raw-q)).max()),contact=times(ct[:,i]>0),jaw_contact=times((ct[:,i]&96)>0),bilateral=times(both[:,i]>0),peak_ball_z=pos[:,i,2].max()*1000,grasp=first(sustained),lift=first(raised),carry=first(carried),placed=placed)
 np.savez(S/(name+'.npz'),q=q,raw=raw,tcp=tcp,dist=target,center=jawdist,span=gap,pos=pos,valid=valid,lowest=low,mesh_distance_capped=nearest,contacts=ct,blocked=rejected)
 dump(S/(name+'-stats.json'),result)
 print(name,result)
if __name__=='__main__':
 for k in sys.argv[1:]:summary(k)
