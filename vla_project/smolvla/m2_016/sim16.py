from world import *
import ctypes as ct
from functools import lru_cache
S=Path('simulation')
def matrices(q):
 m=c.fk(q);return np.ascontiguousarray([m[k] for k in c.NODES],np.float64)
def initial():
 return np.array(read(U/'sim.json')['rows'][0]['q'])
def frame(v,q,pos,i):
 offset=np.array(pos)-balls
 v.models[8:10,:3,3]=offset[1:]
 return c.SimulatorCamera.frame(v,q,offset[0],i)
@lru_cache(None)
def hulls():
 pts=[]
 for j,k in enumerate(c.NODES):
  p=np.unique(c.load_triangles(k).reshape(-1,3),axis=0)
  for a in ([p[p[:,2]<.072],p[p[:,2]>=.072]] if j==5 else [p]):
   pts.append((j,np.ascontiguousarray(a,np.float64)))
 return pts
class Bullet:
 def __init__(self,q):
  l=self.lib=ct.CDLL(str(Path('cache/contact16.so').resolve()));ptr=ct.c_void_p
  l.create.argtypes=[ptr,ptr];l.create.restype=ptr;l.hull.argtypes=[ptr,ct.c_int,ptr,ct.c_int,ptr];l.hull.restype=None
  l.tick.argtypes=[ptr,ptr,ptr];l.tick.restype=ct.c_int;l.destroy.argtypes=[ptr];l.destroy.restype=None
  self.obj=l.create(balls.ctypes.data,baskets.ctypes.data);m=matrices(q)
  for k,p in hulls():l.hull(self.obj,k,p.ctypes.data,len(p),m.ctypes.data)
 def __del__(self):
  if hasattr(self,'obj'):self.lib.destroy(self.obj)
 def move(self,q,y):
  # Simulated servo envelope, preserving the raw policy action separately.
  target=q+np.clip(np.clip(y,lim[:,0],lim[:,1])-q,-.2,.2)
  back=q;blocked=0;contacts=[];env=0;buf=np.empty(27);o=buf[:24].reshape(3,8);prior=0
  for j in range(1,25):
   attempt=q+(target-q)*j/24 if not blocked else back
   mat=matrices(attempt);flag=self.lib.tick(self.obj,mat.ctypes.data,buf.ctypes.data);prior=max(prior,buf[24]);env=max(env,buf[26])
   if flag:blocked|=flag
   else:back=attempt
   contacts.append(o.copy())
  assert np.isfinite(o).all()
  data=np.array(contacts)
  return back,dict(block=blocked,environment_overlap_mm=1000*env,contact_bits=data[:,:,6].astype(int).T.tolist(),prior_overlap_mm=1000*prior,requested=target.tolist(),contacts=np.bitwise_or.reduce(data[:,:,6].astype(int),axis=0).tolist(),depth_mm=(1000*data[:,:,7].max(0)).tolist(),bilateral=((data[:,:,6].astype(int)&96)==96).sum(0).tolist(),vel=o[:,3:6].tolist(),pos=o[:,:3].tolist(),min_z=data[:,:,2].min(0).tolist())
class Trial:
 def __init__(self,mode,view):
  self.view=view;self.mode=mode;self.q=initial();self.pos=balls.copy();self.k=0
  if mode=='bullet':
   self.q=np.clip(self.q,*lim.T)
   if len(sys.argv)>2 and sys.argv[2]=='open':self.q=np.radians([-2,-83,160,0,0,60])
   if len(sys.argv)>2 and sys.argv[2]=='neutral':self.q=np.radians([-2,-83,160,0,0,2])
  self.engine=Bullet(self.q) if mode=='bullet' else None
 def render(self):
  i=self.k;self.k+=1
  rgb=frame(self.view,self.q,self.pos,i)
  im=np.zeros((256,256,3),np.uint8)
  im[26:230]=cv2.resize(rgb[32:288],(256,204),interpolation=cv2.INTER_AREA)
  return im
 def state(self):
  return dict(q=self.q.tolist(),pos=self.pos.tolist(),tcp=c.tcp(self.q).tolist())
 def step(self,y):
  if self.engine:
   self.q,diag=self.engine.move(self.q,np.asarray(y));self.pos=np.array(diag['pos'])
  else:self.q=np.asarray(y);diag={}
  return dict(**self.state(),diagnostics=diag,raw=y)
def view(mode):
 v=View(320,True)
 if mode=='bullet':
  # ABC ball centroids around (153,150) in the 256 square. Orthographic approximation only.
  c.CAMERA[:]=[.119,.075,.06,.005,-.07,1,.91]
  v.table[:]=np.uint8(np.clip(v.floor().astype(float)*[.66,.81,.87],0,255))
 return v
if __name__=='__main__':
 if sys.argv[1]=='check':
  for k in ['reference','bullet']:
   t=Trial(k,view(k));a=t.render();cv2.imwrite(str(S/(k+'.png')),a)
   if k=='reference':assert np.array_equal(a,cv2.imread(str(U/'visual/sim000.png')))
   if t.engine:
    print(t.step(t.q.tolist()))
    print(t.step((t.q+[.05,0,0,0,0,0]).tolist())['diagnostics'])
 else:
  mode=sys.argv[1];v=view(mode);t=Trial(mode,v)
  def observe():
   return dict(**t.state(),rgb=base64.b64encode(t.render()[:,:,::-1].copy().tobytes()).decode())
  print(json.dumps(observe()),flush=True)
  for line in sys.stdin:
   y=json.loads(line)
   if y=='new':t=Trial(mode,v);steps=[]
   else:steps=[t.step(x) for x in y]
   print(json.dumps(dict(**observe(),steps=steps),allow_nan=False),flush=True)
