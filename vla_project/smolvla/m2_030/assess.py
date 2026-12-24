from arm30 import *
from play29 import adapted,score28
judge=adapted(score28.judge)
def strict(a,cfg,init):
 hz=cfg['hz'];n=hz//5;stride=hz//120;steps=[]
 for i in range(n-1,len(a),n):
  b=a[i-n+1:i+1];o=b[:,6:63];q=b[-1,:6];bits=o[:,6].astype(int).reshape(24,stride)
  flags=np.zeros((3,24),int);flags[0]=np.bitwise_and.reduce(bits,axis=1)
  pos=np.array([o[-1,:3],[8,8,8],[8,8,8]])
  diagnostics=dict(contact_bits=flags,block=np.bitwise_or.reduce(b[:,63].astype(int)),depth_mm=[o[:,7].max()*1000,0,0],environment_overlap_mm=o[:,26].max()*1000,vel=[o[-1,3:6],[0]*3,[0]*3])
  steps.append(dict(q=q,tcp=c.tcp(q),pos=pos,raw=q,diagnostics=diagnostics))
 return judge([dict(steps=steps,q=init,pos=np.array([np.array(cfg['pt'])/1000,[8]*3,[8]*3]))],'01')
def assess(path):
 v=read(path);cfg=v['cfg'];name=cfg['name'];hz=cfg['hz']
 with np.load(path.with_suffix('.npz')) as f:
  a=f['a'];stage=f['stage'];init=f['init'];drive=f.get('drive',np.empty(0));sub=f.get('sub',np.empty(0))
 assert np.isfinite(a).all() and np.allclose(a[0,6:9]*1e3,cfg['pt'],atol=.02)
 q=a[:,:6];o=a[:,6:63];bits=o[:,6].astype(int)
 assert not np.any(o[0,30:34]) and not bits[0]
 m=a[:,67:].reshape(-1,3,3)
 pos=o[:,:3]*1000
 local=np.einsum('ij,ijk->ik',pos-a[:,64:67],m)
 tcp=a[:,64:67]+m[:,:,2]*115.428
 dist=np.linalg.norm(pos-tcp,axis=1)
 depth=max(o[:,7].max(),o[:,26].max())*1000
 both=((bits&96)==96)&(o[:,30]>.001)&(o[:,32]>.001)
 rising=both&(o[:,2]>=.0425)&(o[:,45]==0)
 edge=np.diff(np.r_[False,rising,False].astype(int));i,j=max(zip(np.flatnonzero(edge==1),np.flatnonzero(edge==-1)),key=lambda t:t[1]-t[0],default=(0,0))
 hold=(j-i)/hz
 end=j if j else len(o);sti=(stage=='HOLD')&rising
 selection=sti if sti.any() else rising if rising.any() else both
 slip=np.linalg.norm(local[i:j]-local[i],axis=1).max() if j else None
 rel=np.flatnonzero(stage=='RELEASE')
 release=bool(len(rel) and np.any(both[max(0,rel[0]-int(.1*hz)):rel[0]+1]) and not (bits[-hz:]&96).any() and np.max(q[rel,5])-q[rel[0]-1,5]>np.deg2rad(3))
 executed=o[:,42].copy()
 for u in np.flatnonzero(a[:,63]):executed[u]=executed[u-1] if u else np.inf

 ok=v['result']['success']
 issues=[]
 for cond,label in [(np.any(a[:,63].astype(int)&1),'桌面'),(np.any(a[:,63].astype(int)&6),'框或自碰'),(depth>.5,'穿透'),(v['result']['bad'],'越限'),(np.any(bits&31) or o[:,53].any(),'非指部'),(abs(o[:,52]).max()>cfg['torque']+.0001,'J6法向负载超限')]:
  if cond:issues.append(label)
 if j and (np.ptp(q[:i+1,5])<np.deg2rad(3) or tcp[i:j,2].max()-tcp[:i,2].min()<15):issues.append('未主动闭合抬升')
 if len(drive):
  assert np.all(abs(drive[:,:6])<=np.array([1.4,2.8,1.4,.8,.45,cfg['torque']])+1e-6)
 if len(sub) and (sub[:,9].max()>.0005 or sub[:,28].max()>.0005):issues.append('细步穿透')
 if len(sub) and not np.isfinite(sub).all():issues.append('数值异常')
 if name.startswith('V'):
  logs=[read(f) for f in (Z/'policy').glob(name+'-*.json')]
  if any(np.any((np.array(l['action'])<lo-1e-6)|(np.array(l['action'])>hi+1e-6)) for l in logs):issues.append('模型原始越限')
 legacy=strict(a,cfg,init) if ok and cfg['basket'] and not cfg['solo'] else None
 pick=bool(ok and not issues and hold>=2 and not name.startswith('layer'))
 place=bool(pick and legacy and legacy['success'] and release and np.all(o[-hz:,45]==512))
 if '模型原始越限' in issues:code=10
 elif issues and '桌面' in issues:code=4
 elif issues and '越限' in issues:code=1
 elif issues:code=9
 elif pick:code=12
 elif hold>0:code=8
 elif longest(both)>=.4*hz:code=7
 elif both.any():code=7
 elif np.ptp(pos[:,:2],axis=0).max()>10:code=5
 elif (bits&96).any():code=6
 else:code=3
 def avg(k):return o[selection,k].mean() if selection.any() else None
 row=dict(name=name,solo=cfg['solo'],mode=cfg['mode'],hz=hz,mu=cfg['mu'] if cfg['mu']>=0 else .51,K=cfg['K'],thickness=cfg['t'],seconds=len(q)/hz,near_mm=dist.min(),clear_proposed_mm=o[:,42].min()*1000,clear_executed_mm=executed.min()*1000,eligible=not name.startswith('layer'),finite_motor=bool(len(drive)),both_s=longest(both)/hz,peak_mm=pos[:,2].max()-22.5,hold_s=hold,rest_hold_s=longest(sti)/hz,slip_mm=slip,normal_F=avg(30),normal_M=avg(32),shear_F=avg(31),shear_M=avg(33),depth_mm=depth,table_ticks=int(np.count_nonzero(a[:,63].astype(int)&1)),released=release,pick=pick,placed=place,code=code,issues=' '.join(issues),old_reason=legacy['reason'] if legacy else '',start=i,end=j,active_force_z=drive[sti,20].mean() if len(drive) and sti.any() else None)
 return row
if __name__=='__main__':
 import sys
 paths=sorted(runs.glob('*.json'))
 if len(sys.argv)>1:paths=[runs/(k+'.json') for k in sys.argv[1:]]
 rows=[]
 for path in paths:
  d=assess(path);rows.append(d)
  if len(sys.argv)>1:print(d['name'],d['pick'],d['placed'],d['old_reason'],d['issues'],d['hold_s'])
 if len(sys.argv)==1:
  save(Z/'scores.json',rows)
  with open(Z/'scores.csv','w',encoding='utf-8-sig') as f:
   w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
  print(len(rows),sum(v['pick'] for v in rows),sum(v['placed'] for v in rows))
