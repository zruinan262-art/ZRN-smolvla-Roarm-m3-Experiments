"""021.6 仅以共同 D 窗口选模。E 与闭环只报告。"""
from audit import *
results=[];ref=np.load('../M2-016/predictions/D-800.npz')
for m in [16,18]:
 root=Path(f'../M2-0{m}');v=read(root/'manifests/validation.json')
 for s in read(root/'selection.json')['history']:
  step=s['step'];a=np.load(root/f'predictions/D-{step}.npz')
  assert all(np.array_equal(a[k],ref[k]) for k in ['ids','states','target'])
  mask=np.array([v[str(i)]['steps'] for i in a['ids']])
  def delta(y):return np.degrees(np.diff(np.concatenate([a['states'][:,None],y],axis=1),axis=1))
  u=delta(a['target']);y=a['pred'];d=delta(y)
  def rate(k,sign):
   gt=((mask==k)&(u[:,:,5]*sign>=3)).any(1);hit=(d[:,:,5]*sign>=3).any(1)
   return [int(hit[gt].sum()),int(gt.sum())]
  s.update(model=m,close_hit=rate(2,-1),release_hit=rate(6,1),limit=float(((y<lim[:,0])|(y>lim[:,1])).any(2).mean()),accel=float(abs(np.diff(d,axis=1)).mean()),sha=read(root/f'checkpoints/step-{step:04}/info.json')['sha'])
  if m==18 and step==0:
   assert np.allclose(y,ref['pred'],atol=1e-6)
   continue
  results.append(s)
for keys,name in [(['mae','moving','j6'],'front3'),(['mae','moving','j6','closing','release','limit','accel'],'front7')]:
 x=np.array([[s[k] for k in keys] for s in results])
 for s,row in zip(results,x):s[name]=not ((x<=row).all(1)&(x<row).any(1)).any()
for s in results:print(s['model'],s['step'],s['front3'],s['front7'],s['close_hit'],s['release_hit'],round(s['limit'],3),round(s['accel'],2),round(s['score'],3))
dump('pareto.json',results)
