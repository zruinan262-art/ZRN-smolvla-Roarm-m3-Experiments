from audit import *
def ranking():
 ids=read('manifests/sampling.json')['validation'];lookup=read('manifests/validation.json')
 stage=np.array([lookup[str(i)]['steps'] for i in ids])
 data=[];low=None;stale=0
 for f in sorted(Path('checkpoints').glob('step-*/info.json')):
  info=read(f);v=info['evaluation'];s=v['step'];z=np.load(f'predictions/D-{s}.npz')
  assert list(z['ids'])==ids
  v['prior_score']=v['score']
  v['carry']=float(np.abs(np.degrees(z['pred']-z['target'])[stage==5]).mean())
  v['score']=sum(v[k]*w for k,w in read('manifests/dynamic.json')['weights'].items())
  v['val_loss']=info['validation_loss']
  if low is not None:
   v['gain_vs_best']=1-v['score']/low
   stale=0 if v['gain_vs_best']>=.02 else stale+1
  low=min(v['score'],low) if low else v['score']
  data.append(v)
 return dict(history=data,stale=stale,best=min(data[1:],key=lambda v:v['score'])['step'],including_initial=min(data,key=lambda v:v['score'])['step'])
