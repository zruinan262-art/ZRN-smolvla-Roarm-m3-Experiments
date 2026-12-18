"""比较两组相机外参假设下的目标位移与原始预测响应。不拟合/修改动作。"""
from live_metrics import *
from itertools import combinations
def shift():
 result={}
 positions={'left':(470,749),'right':(704,749),'upper':(587,632),'lower':(587,866)}
 for o in ('original','cw90'):
  rec=[]
  for seed in range(20261216,20261219):
   ref=arr(obs/f'probe-{o}-{seed}-left.json')
   paths={'center':tcp(ref)}
   for reg,uv in positions.items():
    f=folder/f'additional/shift-{o}-{seed}-{reg}.json'
    if not f.exists():break
    item=json.loads(f.read_text())
    assert item['labels']['xy']==list(uv) and np.allclose(item['state'],q) and item['seed']==seed
    paths[reg]=tcp(arr(f))
   if len(paths)!=5:continue
   for cn,cam in [('A',x),('B',x2)]:
    points={k:world([uv],cam,18.)[0] for k,uv in {**positions,'center':(587,749)}.items()}
    corners={}
    for key in positions:
     pts=paths[key]
     target=points[key]
     base=points['center']
     delta=pts[-1,:2]-paths['center'][-1,:2]
     shift=target[:2]-base[:2]
     corners[key]=dict(assumed_target_mm=target.tolist(),endpoint_mm=pts[-1].tolist(),min_distance_mm=np.linalg.norm(pts-target,axis=1).min(),fixed_prediction_min_distance_mm=np.linalg.norm(paths['center']-target,axis=1).min(),endpoint_response_mm=delta.tolist(),response_gain=float(delta@shift/(shift@shift)))
    pairs=[]
    for minus,plus in [('left','right'),('upper','lower')]:
     v=(points[plus]-points[minus])[:2]
     m=(paths[plus][-1]-paths[minus][-1])[:2]
     pairs.append(dict(pixel_axis='u' if minus=='left' else 'v',predicted_delta_mm=m.tolist(),expected_delta_mm=v.tolist(),alignment=float(m@v/np.linalg.norm(m)/np.linalg.norm(v)),projected_gain=float(m@v/(v@v))))
    rec.append(dict(seed=seed,camera=cn,cases=corners,opposite_pairs=pairs))
  if not rec:continue
  result[o]=rec
  for cam in ['A','B']:
   subset=[r for r in rec if r['camera']==cam]
   v=[c for r in subset for c in r['cases'].values()]
   print(o,cam,'n=',len(v),'min/max nearest',np.round([min(r['min_distance_mm'] for r in v),max(r['min_distance_mm'] for r in v)],1),'mean delta vs fixed',round(np.mean([r['min_distance_mm']-r['fixed_prediction_min_distance_mm'] for r in v]),1),'directions +',sum(r['response_gain']>0 for r in v))
   print('paired gains',np.round([[e['projected_gain'] for e in r['opposite_pairs']] for r in subset],2))
 full=len(result)==2 and all(len(v)==6 for v in result.values())
 (folder/('shift-summary.json' if full else 'shift-partial.json')).write_text(json.dumps(result,indent=2))
def cross():
 plan=json.loads((folder/'plan.json').read_text())
 result={}
 def compare(f,g):
  b,c=arr(f),arr(g)
  return dict(mae=float(abs(b-c).mean()),avg_tcp_change_mm=float(np.linalg.norm(tcp(b)-tcp(c),axis=1).mean()))
 for key,row in plan.items():
  partner=folder/f'additional/cross-{key}-live-live.json'
  if not partner.exists(): continue
  src=folder/f'chunks/{key}-front.json'
  if not src.exists():continue
  v1=folder/f'additional/cross-{key}-v1.json'
  if not v1.exists():v1=obs/f"probe-original-{20261216+row['episode']}-left.json"
  if not v1.exists():continue
  s=folder/f'additional/cross-{key}-source-live.json'
  l=folder/f'additional/cross-{key}-live-source.json'
  assert len({json.loads(f.read_text())['seed'] for f in [partner,src,s,l,v1]})==1
  result[key]=dict(image_at_source_state=compare(src,l),image_at_live_state=compare(s,partner),state_at_live_image=compare(l,partner),state_at_source_image=compare(src,s),language_at_live=compare(partner,v1))
 if result:
  print('cross n=',len(result),{k:round(float(np.mean([v[k]['mae'] for v in result.values()])),5) for k in next(iter(result.values()))})
  (folder/('cross-summary.json' if len(result)==6 else 'cross-partial.json')).write_text(json.dumps(result,indent=2))
if __name__=='__main__':shift();cross()
