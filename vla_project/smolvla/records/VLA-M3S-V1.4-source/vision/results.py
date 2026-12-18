"""按同一示范的相同状态、同一随机种子配对。汇总覆盖全条件的组。"""
from pathlib import Path
import json,hashlib,numpy as np
read=lambda p:json.loads(p.read_text())
root=Path(__file__).resolve().parent
out=root/'chunks'
plan=read(root/'plan.json')
stats=read(root.parent/'SMOL-FAST-TRACK-001/checkpoint-normalization.json')['policy_preprocessor_step_5_normalizer_processor.safetensors']
std=np.array(stats['action.std'])
conditions=['both','front','other-front','swap-front','swap-wrist']
def avg(a):return dict(mean=float(a.mean()),median=float(np.median(a)),q25=float(np.quantile(a,.25)),q75=float(np.quantile(a,.75)))
def evaluate(phase):
 blocks=[];sec={k:[] for k in conditions}
 for key,row in plan.items():
  if not key.startswith(phase+'-') or not all((out/f'{key}-{s}.json').exists() for s in conditions):continue
  ref=np.array(row['reference'])
  acts={'hold':np.tile(row['state'],(50,1))}
  for cond in conditions:
   item=read(out/f'{key}-{cond}.json')
   assert item['state']==row['state'] and item['seed']==20261216+row['episode'] and item['task']==row['task']
   assert item['actuator_commands']==0 and item['labels']['condition']==cond
   expected={'front':plan[row['donor'] if cond in ('other-front','swap-front') else key]['front']['sha256']}
   if cond not in ('front','other-front'):expected['wrist']=plan[row['donor'] if cond=='swap-wrist' else key]['wrist']['sha256']
   assert item['image_sha256']==expected
   sec[cond].append(item['seconds'])
   a=np.array(item['actions'])
   assert a.shape==ref.shape==(50,6) and np.isfinite(a).all()
   acts[cond]=a
  scores={}
  for k,v in acts.items():
   error=abs(v-ref)
   scores[k]=dict(mae=float(error.mean()),first10=float(error[:10].mean()),last10=float(error[-10:].mean()),scaled=float((error/std).mean()),axis=error.mean(0).tolist())
  blocks.append(dict(key=key,partner=row['donor'],state_distance=row['state_distance'],scores=scores))
 if not blocks:return {}
 agg={};comparisons={}
 for k in scores:
  agg[k]={field:avg(np.array([b['scores'][k][field] for b in blocks])) for field in ['mae','first10','last10','scaled']}
  agg[k]['axis_mean']=np.mean([b['scores'][k]['axis'] for b in blocks],0).tolist()
  if k in sec:agg[k]['seconds']=avg(np.array(sec[k]))
 # B - A 的差为正代表 A 误差较低。只报描述性统计。合作示范之间有重复借图，不能视作独立样本。
 for b,a in [('front','both'),('other-front','front'),('swap-front','both'),('swap-wrist','both'),('hold','front'),('hold','both')]:
  diff=np.array([v['scores'][b]['mae']-v['scores'][a]['mae'] for v in blocks])
  comparisons[b+' minus '+a]=dict(**avg(diff),positive=int((diff>0).sum()),negative=int((diff<0).sum()),ties=int((diff==0).sum()))
 return dict(n=len(blocks),results=agg,paired=comparisons,records=blocks)
if __name__=='__main__':
 result={k:evaluate(k) for k in ('early','near')}
 for k,v in result.items():
  if v:
   print(k,v['n'],{cond:round(row['mae']['mean'],4) for cond,row in v['results'].items()})
   print({key:(round(row['mean'],4),row['positive']) for key,row in v['paired'].items()})
 target='camera-summary.json' if all(r and r['n']==36 for r in result.values()) else 'camera-partial.json'
 (root/target).write_text(json.dumps(result,indent=2,allow_nan=False))
