from local import *
def experiment(ep):
 # 取实录闭合后首个上升 60 mm 区段，保留原腕部姿态，沿实录 TCP 平滑路径抬起，停稳并反向放回
 d=next(d for d in meta if d['ep']==ep);assert d['split'] in ('train','validation','test')
 arr=fk(d);j,k,l,h=key(d);p=np.r_[base[d['layout'][:2]][:2],22.5]
 r=arr['ref'];v=gaussian_filter1d(r,1.5,axis=0,mode='nearest')
 def center(q):return matrices(q)[5,:3]@[12.9,0,104,1000]
 def correction(q,goal):
  def adj(x):return np.r_[x,-x[1]-x[2],0,0]
  sol=least_squares(lambda x:center(q+adj(x))-goal,np.zeros(3),bounds=(-.15,.15))
  return q+adj(sol.x)
 anchor=correction(v[k],p);dx=anchor-v[k]
 name='lift'+ep[-3:]
 s=Sim(name,**dict(formal,pt=p),q=r[0],mode='local_lift')
 def move(y,n,st,grip=False):
  a=s.q.copy()
  for i in range(1,n+1):s.step(a+(y-a)*i/n,st,grip)
 for i in range(1,j-5):
  w=np.clip((i-j+45)/30,0,1)
  move(v[i]+dx*w,48,'APPROACH')
 move(np.r_[anchor[:5],v[j-6,5]],240,'ALIGN')
 for i in range(720):
  s.step(s.q,'CLOSE',True)
  if min(s.o[30],s.o[32])>.45:break
 move(s.q,120,'CHECK',True)
 seq=np.array([center(q) for q in v[k:l]])
 n=np.flatnonzero(seq[:,2]>=seq[0,2]+60)[0]
 b=seq[n]-seq[0];b*=60/b[2]
 lift=correction(anchor,p+b)
 s.cfg.update(ep=ep,j=j,k=k,lift_target_slot=int(k+n),lift_delta=b,align_delta=dx)
 for target,st in [(lift,'LIFT'),(anchor,'LOWER')]:
  q=s.q.copy()
  for i in range(1,481):
   f=i/480;s.step(q+(target-q)*f*f*(3-2*f),st,True)
  if st=='LIFT':move(s.q,600,'HOLD',True)
 move(np.r_[anchor[:5],1.28],200,'RELEASE')
 move(np.r_[lift[:5],1.28],480,'RETREAT')
 move(s.q,240,'REST')
 s.finish()
if __name__=='__main__':
 with Pool(2) as pool:pool.map(experiment,['EP-000002','EP-000010'])
