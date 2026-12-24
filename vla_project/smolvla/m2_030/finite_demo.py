from robust import *
from scipy.ndimage import gaussian_filter1d
def run(pair):
 d,kind=pair;ep=d['ep'];name='D'+kind+ep[-3:]
 if (runs/(name+'.json')).exists():return

 arr=fk(d);r=arr['ref'].copy();p=np.r_[base[d['layout'][:2]][:2],22.5]
 j,k,l,h=key(d)
 if kind=='B':
  r=gaussian_filter1d(r,.75,axis=0,mode='nearest');r[0]=arr['ref'][0]
 s=Sim(name,**dict(best,pt=p,motor=True),q=r[0],mode=kind)
 s.cfg.update(episode=ep,split=d['split'],missing=int((~arr['ok']).sum()),events=[j,k,l,h])
 a=np.linalg.norm(arr['tcp']+[0,0,12.941]-p,axis=1)
 before=np.flatnonzero(a[:j]<100)
 cut=min(j-8,int(before[0]) if len(before) else j-15)
 def segment(y,n,stage,soft=False,grip=False):
  q=s.q.copy()
  for m in range(n):
   u=(m+1)/n
   if soft:u=u*u*(3-2*u)
   s.step(q+u*(y-q),stage,grip)
 valid=arr['ok'].astype(bool);times=arr['time']
 assert valid[0] and np.isfinite(times[valid]).all()
 last=0
 for i in range(1,len(r)):
  if not valid[i]:continue
  n=round((times[i]-times[0])*s.hz)-round((times[last]-times[0])*s.hz)
  assert 0<n<2*s.hz
  if i-last>1 and not(kind=='C' and cut<=i<=k+1):
   pause=max(0,n-round(.2*s.hz))
   segment(s.q.copy(),pause,'GAP_HOLD');n-=pause
  last=i
  n=round(n*1.25) if kind=='B' else n
  stage='APPROACH' if i<j else 'CLOSE' if i<=k else 'CARRY' if i<l else 'RELEASE' if i<=h else 'RETREAT'
  # 保留整条原始五轴运动和实录释放点，仅接触时切入 J6 力反馈
  if kind=='C' and j-5<=i<l:
   q=s.q.copy()
   for tick in range(n):
    if 'feedback' not in s.cfg and (s.o[30]>.1 or s.o[32]>.1):s.cfg['feedback']=i
    s.step(q+(r[i]-q)*((tick+1)/n),stage,'feedback' in s.cfg)
  else:segment(r[i],n,stage)
 s.finish()
if __name__=='__main__':
 priority=['002','010','021','020']
 order=sorted(meta,key=lambda d:priority.index(d['ep'][-3:]) if d['ep'][-3:] in priority else 9)
 with Pool(4) as pool:pool.map(run,[(d,k) for d in order for k in 'ABC'],chunksize=1)
