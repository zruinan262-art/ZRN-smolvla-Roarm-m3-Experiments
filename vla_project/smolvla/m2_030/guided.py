"""附加训练集分解。保留实录接近前缀、搬运轨迹进度和撤离后缀，局部借用几何控制。"""
from matrix import *
from scipy.ndimage import gaussian_filter1d
def correct(d):
 assert d['split']=='train'
 ep=d['ep'];name='guided'+ep[-3:]
 if (runs/(name+'.json')).exists():return
 arr=fk(d);r=arr['ref'];p=np.r_[base[d['layout'][:2]][:2],22.5]
 j,k,l,h=key(d);tcp=arr['tcp']+[0,0,12.941]
 cut=np.flatnonzero(np.linalg.norm(tcp-p,axis=1)<115)
 start=min(int(cut[0]) if len(cut) else j-10,j-10)
 end=min(h+8,len(r)-1)
 s=Sim(name,**dict(formal,pt=p),q=r[0],mode='demo_oracle')
 s.cfg.update(episode=ep,start=start,resume=end,events=[j,k,l,h])
 def move(y,dur,st,ease):
  q=s.q.copy();n=round(dur*s.hz)
  for a in range(1,n+1):
   t=a/n;s.step(q+(y-q)*(t*t*(3-2*t) if ease else t),st)
 for i in range(1,start):move(r[i],.2,'DEMO_IN',False)
 pre=s.goal(s.o[:3]*1000+[0,0,60],1.24)
 move(pre,max(1.8,abs(pre-s.q).max()*1.7),'LOCAL',True)
 s.pick('local')
 if s.o[2]>.045 and (int(s.o[6])&96)==96:
  # 以示教抬升至松爪段三维路径累计长度控制搬运速度
  pts=gaussian_filter1d(tcp[k:l+1],2,axis=0)
  prog=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
  prog/=prog[-1]
  u=np.interp(np.linspace(0,1,s.hz*5),np.linspace(0,1,len(prog)),prog)
  u=gaussian_filter1d(u,.4*s.hz);u=(u-u[0])/(u[-1]-u[0])
  top=box+[-16,-6,98];a=s.q.copy();b=ik(top,.8,.83,s.cfg['x'])
  for g in u:s.step(a+g*(b-a),'DEMO_CARRY',True)
  for _ in range(s.hz):s.step(s.q,'ABOVE',True)
  move(ik(top,1.32,.83,s.cfg['x']),.85,'RELEASE',True)
 else:move(np.r_[s.q[:5],1.32],.85,'RELEASE',True)
 move(s.q,1.5,'REST',False)
 move(r[end],max(2,abs(r[end]-s.q).max()*1.7),'REJOIN',True)
 for i in range(end+1,len(r)):move(r[i],.2,'DEMO_OUT',False)
 s.finish()
if __name__=='__main__':
 with Pool(3) as pool:pool.map(correct,[d for d in meta if d['split']=='train'])
