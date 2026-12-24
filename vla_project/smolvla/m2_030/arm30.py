from params import *
from active_candidate import activate
from scipy.spatial import ConvexHull
from math import sin,cos,atan2,acos,hypot,pi
import json,time
activate()
Z=Path('../M2-030');runs=Z/'runs';runs.mkdir(exist_ok=True)
lo,hi=np.array(src.bounds).T
origin=np.array([*base['中央'][:2],22.5]);box=np.array(base['box'])
def ik(pt,angle,tilt=.22,x=13.1,z=104.,roll=pi/2):
 # Analytic planar inverse of J2..4. Tool aligned with radial plane.
 a=pi-tilt
 r=hypot(*pt[:2])-(53.653+z)*sin(a)-(15.147+x)*cos(a)
 h=pt[2]-136-(53.653+z)*cos(a)+(15.147+x)*sin(a)
 l=hypot(30,236.815);b=144.586
 beta=acos(np.clip((r*r+h*h-l*l-b*b)/(2*l*b),-1,1))
 s=atan2(r,h)-atan2(b*sin(beta),l+b*cos(beta))
 return np.array([atan2(pt[1],pt[0]),s-atan2(30,236.815),beta+atan2(30,236.815),a-s-beta,roll,angle])
def hulls(t,split,skin=False):
 for k,p in rawh:
  if k==5 and p[:,2].min()>.072 and t:
   p=p.copy();p[(p[:,0]>-.0102)&(p[:,2]>.079),0]+=t/1000
  if k==6 and (split or t):
   for mask in [p[:,0]<=(.027 if skin else .022),p[:,0]>=(.023 if skin else .018)]:
    v=p[mask].copy()
    if v[:,0].max()>.03:v[(v[:,1]<-.0059)&(v[:,0]>.022),1]-=t/1000
    yield k,v
   continue
  yield k,p
def compact(p):return p[ConvexHull(p).vertices]
class Sim:
 def __init__(self,name,pt=origin,solo=False,hz=240,mu=-1.,K=0.,D=10.,t=0.,split=False,mass=.025,it=40,basket=False,tilt=.22,x=13.1,z=104.,force=2.,speed=.28,q=None,seed=0,mode='oracle',torque=.22,sheet=False,gain=.035,motor=False,skin=False):
  self.cfg={k:v for k,v in locals().items() if k not in ('self','__class__')}
  self.hz=hz;self.solo=solo;self.name=name;self.force=force;self.speed=speed;self.torque=torque
  self.target=np.array(pt,float);self.goal=lambda v,a:ik(v,a,tilt,x,z)
  self.q=self.goal(self.target+[0,0,60],1.24) if q is None else q.copy()
  self.drive=[];self.vel=np.zeros(6);self.load=np.zeros(6)
  self.inertia=np.array([.026,.037,.009,.002,.00065,.00045])
  self.visc=np.array([.11,.15,.08,.05,.025,.02])
  self.limit=np.array([1.4,2.8,1.4,.8,.45,torque])
  self.initial=self.q.copy();self.z0=matrices(self.q)[5].copy()
  self.o=np.zeros(57);self.o[:3]=self.target/1000;self.log=[]
  self.sub=[];self.stage=[];self.bad=False;self.control=[];self.lastM=None
  l=self.lib=ct.CDLL(str((Z/('skin/contact.so' if skin else 'motor/contact.so' if motor else 'contact.so')).resolve()))
  ptr=ct.c_void_p;db=ct.c_double
  l.config22.argtypes=[db]*4;l.config22(mass,.6,hz,it);l.extra.argtypes=[db]*3+[ct.c_int];l.extra(K,D,mu,basket)
  l.plane(1);l.create.argtypes=[ptr,ptr];l.create.restype=ptr;l.hull.argtypes=[ptr,ct.c_int,ptr,ct.c_int,ptr];l.tick.argtypes=[ptr]*4;l.destroy.argtypes=[ptr]
  pts=self.target*.001;b=box*.001;self.obj=l.create(pts.ctypes.data,b.ctypes.data)
  m=self.matrix(self.q)
  self.geom=[]
  for k,p in hulls(0 if sheet else t,split,skin):
   if solo and k<5:continue
   p=np.ascontiguousarray(p,dtype=float)
   l.hull(self.obj,k,p.ctypes.data,len(p),m.ctypes.data)
   if k>=2:self.geom.append((k,compact(p)))
  if sheet:
   from itertools import product
   assert split and t>0
   for k,dims in [(5,[[-10.1,-10.1+t],[-13,13],[82,109]]),(6,[[28,57],[-6-t,-6],[-32,-6]])]:
    p=np.array(list(product(*dims)),dtype=float)/1000
    l.hull(self.obj,k,p.ctypes.data,-8,m.ctypes.data)
    self.geom.append((k,p))
  assert np.all(self.q>=lo)&np.all(self.q<=hi),self.q
 def matrix(self,q):return matrices(q)
 def __del__(self):
  if hasattr(self,'obj'):self.lib.destroy(self.obj)
 def step(self,y,stage,grip=False,vmax=1.):
  o=self.o;dt=1/self.hz
  if np.any(y<lo-1e-6) or np.any(y>hi+1e-6):self.bad=True
  dq=np.clip((np.clip(y,lo,hi)-self.q)/dt,-vmax,vmax)
  if grip:
   f=max(o[32],abs(o[52])/.06)
   dq[5]=np.clip((f-self.force)*self.cfg["gain"],-self.speed,.5) if f>0 or o[30]>0 else -self.speed
   if self.q[5]<.56:dq[5]=max(0.,dq[5])
  if abs(o[52])>self.torque:dq[5]=max(.3,dq[5])
  if self.cfg['motor']:
   tau=np.clip(self.inertia*(dq-self.vel)/dt+self.visc*self.vel-self.load,-self.limit,self.limit)
   dq=np.clip(self.vel+(tau+self.load-self.visc*self.vel)*dt/self.inertia,-vmax,vmax)
   self.drive.append(np.r_[tau,self.load,self.vel])
  q=np.clip(self.q+dq*dt,lo,hi)
  m=self.matrix(q);o=np.zeros(66);o[42]=10
  # Only refine free flight below release. No change to ball or transforms.
  if stage in ('RELEASE','REST','RETREAT') and self.o[5]<-.12 and not int(self.o[6]) and not self.o[45]:
   n=max(1,int(np.ceil(4200/self.hz)))
   self.lib.config22(self.cfg['mass'],.6,n*self.hz,self.cfg['it'])
   peak=0;flag=0
   for j in range(1,n+1):
    u=self.matrix(self.q+(q-self.q)*(j/n))
    o=np.zeros(66);o[42]=10
    flag|=self.lib.tick(self.obj,u.ctypes.data,o.ctypes.data,None)
    peak=max(peak,o[26]);self.sub.append(np.r_[len(self.log),j/n,o[:57]])
   o[26]=peak
   self.lib.config22(self.cfg['mass'],.6,self.hz,self.cfg['it'])
  else:flag=self.lib.tick(self.obj,m.ctypes.data,o.ctypes.data,None)
  if self.cfg['motor']:
   self.vel=(q-self.q)/dt if not flag else np.zeros(6)
   self.load=o[57:63].copy()
   self.drive[-1]=np.r_[self.drive[-1],o[63:66]]
  o=o[:57]
  if not flag:self.q=q
  else:m=self.matrix(self.q)
  self.o=o
  self.log.append(np.r_[self.q,o,flag,m[5,:3,3]*1000,m[5,:3,:3].ravel()])
  self.control.append(y.copy());self.stage.append(stage)
 def line(self,stage,dur,pt,a,grip=False):
  end=self.goal(pt,a)
  start=self.q.copy();n=round(dur*self.hz)
  for i in range(1,n+1):
   r=i/n;self.step(start+(end-start)*(r*r*(3-2*r)),stage,grip)
 def pick(self,carry=False):
  pt=self.target.copy();a=1.24
  for _ in range(round(.24*self.hz)):self.step(self.q,'OPEN')
  pt[:2]=self.o[:2]*1000
  self.line('ALIGN',.8,pt+[0,0,25],a)
  self.line('DESCEND',.85,pt,a)
  for i in range(round(5*self.hz)):
   self.step(self.q,'CLOSE',True)
   if self.o[30]>.4 and self.o[32]>.4:break
  for i in range(round(.32*self.hz)):self.step(self.q,'CHECK',True)
  top=pt+[0,0,60]
  self.line('LIFT',1.25,top,.8,True)
  self.line('HOLD',2.4,top,.8,True)
  if carry=='local':return
  if carry and self.o[2]>.045 and (int(self.o[6])&96)==96:
   self.cfg['carry']=True
   end=ik(box+[-16,-6,98],.8,.83,self.cfg['x'],self.cfg['z'])
   start=self.q.copy()
   for i in range(3*self.hz):
    r=(i+1)/(3*self.hz);self.step(start+(end-start)*r*r*(3-2*r),'CARRY',True)
   for i in range(round(.65*self.hz)):self.step(self.q,'ABOVE',True)
   self.goal=lambda v,a:ik(v,a,.83,self.cfg['x'],self.cfg['z'])
   top=box+[-16,-6,98]
  self.line('RELEASE',.85,top,1.32)
  self.line('REST',1.4,top,1.32)
 def finish(self):
  a=np.array(self.log);stage=np.array(self.stage);y=np.array(self.control)
  np.savez_compressed(runs/(self.name+'.npz'),a=a,stage=stage,y=y,init=self.initial,sub=np.array(self.sub),drive=np.array(self.drive))
  z=score(a,stage,self.cfg,self.bad)
  save(runs/(self.name+'.json'),dict(cfg=self.cfg,result=z))
  print(self.name,*[z[k] for k in ['both','rise','hold','depth','peak','block','success']],flush=True)
  return z
def longest(mask):
 edge=np.diff(np.r_[False,mask,False].astype(int))
 return max(np.flatnonzero(edge==-1)-np.flatnonzero(edge==1),default=0)
def score(a,stage,cfg,bad):
 hz=cfg['hz'];q=a[:,:6];o=a[:,6:63];bits=o[:,6].astype(int)
 both=((bits&96)==96)&(o[:,30]>.001)&(o[:,32]>.001)
 rise=o[:,2]*1000-22.5
 hold=both&(rise>=20)&(o[:,45]==0)
 depth=max(o[:,7].max(),o[:,26].max())*1000
 block=int(np.count_nonzero(a[:,63]))
 ok=not (bad or block or depth>.5 or np.any(bits&31) or o[:,53].any() or (q<lo-1e-6).any() or (q>hi+1e-6).any())
 stable=longest(hold)/hz
 return dict(both=longest(both)/hz,rise=rise.max(),hold=stable,depth=depth,peak=o[:,[30,32]].max(),block=block,success=bool(ok and stable>=2),bad=bool(bad))
if __name__=='__main__':
 import sys
 for kw in sys.argv[1:]:
  cfg=json.loads(kw);s=Sim(**cfg);s.pick();s.finish()
