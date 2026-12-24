"""训练集局部末端偏移与时间尺度修正。保留示教原始腕部滚转、俯仰及搬运路线。"""
from matrix import *
from scipy.optimize import least_squares
from scipy.ndimage import gaussian_filter1d
def trial(id):
 d=next(d for d in meta if d['ep'].endswith(id));assert d['split']=='train'
 p=np.r_[base[d['layout'][:2]][:2],22.5];ep=d['ep']
 a=fk(d);r=a['ref'].copy();j,k,l,h=key(d)
 # 只在终端求解一次小量 J1/2/3 修正，J4抵消总俯仰变化
 pos=np.r_[formal['x'],0,formal.get('z',104.),1000]
 def adjust(x):return np.r_[x,-sum(x[1:]),0,0]
 def err(x):return matrices(r[k]+adjust(x))[5,:3]@pos-p
 sol=least_squares(err,np.zeros(3),bounds=(-.10,.10));dx=adjust(sol.x)
 print(id,err(np.zeros(3)),err(sol.x),np.degrees(dx),flush=True)
 name='local'+id
 if (runs/(name+'.json')).exists():return
 s=Sim(name,**dict(formal,pt=p),q=r[0],mode='local_feedback')
 s.cfg.update(offset=dx,episode=ep,events=[j,k,l,h])
 smooth=gaussian_filter1d(r,1.5,axis=0,mode='nearest')
 for i in range(1,len(r)):
  w=np.clip(min((i-j+35)/25,(l-i)/25),0,1)
  y=smooth[i]+dx*w
  hold=k-12<=i<l
  stage='APPROACH' if i<j else 'CLOSE' if i<=k else 'CARRY' if i<l else 'RELEASE' if i<=h else 'RETREAT'
  n=max(round(.2*s.hz),round(np.max(abs(y[:5]-s.q[:5]))/.20*s.hz)) if k-10<=i<l else round(.2*s.hz)
  old=s.q.copy()
  for f in range(n):
   active=hold and (i>=k or 'feedback' in s.cfg or s.o[30]>.1 or s.o[32]>.1)
   if active and 'feedback' not in s.cfg:s.cfg['feedback']=i
   s.step(old+(y-old)*((f+1)/n),stage,active)
 s.finish()
if __name__=='__main__':
 with Pool(2) as pool:pool.map(trial,['002','010'])
