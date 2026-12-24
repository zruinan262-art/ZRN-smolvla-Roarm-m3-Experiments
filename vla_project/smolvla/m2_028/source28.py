"""只读取 M2-027 已复核的 12 条 PHONE_TELEOP。"""
import json,math
from pathlib import Path
from functools import lru_cache
runs=Path('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs')
out=runs/'M2-028'
def read(f):return json.loads(Path(f).read_bytes())
def lines(f):return [json.loads(b) for b in Path(f).read_bytes().splitlines()]
def save(f,v):Path(f).write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,indent=1))
items=read(runs/'M2-027/reviewed.json')['episodes']
paths={x['ep']:runs/x['path'] for x in items}
assert len(paths)==12 and len(items)==12
splits={'train':[2,10,11,14,15,18],'validation':[20,21,23],'test':[24,25,26]}
lim=[x['urdf_limits_rad'] for x in read(runs/'M2-007/analysis.json')['axes']]
assert lim[-1]==[0.,1.5]
@lru_cache(None)
def rows(ep):return lines(paths[ep]/'sync.jsonl')
def stamp(r):return [r['tx_ns'],r['rx_ns'],r['front']['camera_ns'],r['wrist']['camera_ns']]
profile=read(out/'model/profile.json')
bounds=profile['limits']
assert profile['baseline']==lim
def eligible(a,b,limits=bounds):
 if not a['ok'] or not b['ok'] or b['slot']!=a['slot']+1:return False
 if any(not 150000000<=y-x<=250000000 for x,y in zip(stamp(a),stamp(b))):return False
 for r in (a,b):
  ts=stamp(r)[1:]
  if max(ts)-min(ts)>50000000 or r['front']['sha256']==r['wrist']['sha256']:return False
  if any(r[k]['repeat'] for k in ('front','wrist')):return False
  q=r['state']['q']
  if len(q)!=6 or any(not lo-1e-8<=x<=hi+1e-8 for x,(lo,hi) in zip(q,limits)):return False
  if round(q[2]*4096/(2*math.pi))<0:return False
 return max(abs(x-y) for x,y in zip(a['state']['q'],b['state']['q']))<=.20
def plan():
 sets={};seen=set()
 for split,nums in splits.items():
  seq=[];layouts=[]
  for n in nums:
   ep=f'EP-{n:06d}';assert ep not in seen;seen.add(ep)
   p=paths[ep];task=read(p/'task.json');layouts.append(task['layout'][:2])
   assert task['mode']=='PHONE_TELEOP' and task['source']=='REAL_DUAL_CAMERA_DEMONSTRATION' and read(p/'outcome.json')['outcome']=='成功'
   assert task['language']=='Pick up the red ball and put it into the basket.'
   a=rows(ep);labels=lines(p/'candidates.jsonl');edge={v['slot']:v for v in labels}
   assert len(edge)==len(labels)
   old=read(p/'segments.json')
   L,H=old['interval']
   ids=lambda rules:[j for j in range(L,H) if eligible(a[j],a[j+1],rules)]
   assert ids(lim)==sorted(edge),ep
   indices=ids(bounds)
   assert set(edge)<=set(indices)
   runs28=[]
   for j in indices:
    if not runs28 or runs28[-1][1]!=j:runs28.append([j,j+1])
    else:runs28[-1][1]+=1
   for lo,hi in runs28:
    seg=[]
    for j in range(lo,hi):
     x,y=a[j:j+2];q=x['state']['q'];target=y['state']['q']
     if j in edge:
      v=edge[j]
      assert v['to_slot']==j+1 and v['q_rad']==q and v['A_rad']==target
      assert v['kind']=='DERIVED_ACTION' and not v['commanded'] and v['mode']=='PHONE_TELEOP'
     else:assert ep=='EP-000026' and max(q[5],target[5])>lim[-1][1]
     seg.append(dict(episode=ep,source=task['source'],slot=j,to=j+1,task=task['language'],layout=task['layout'],split=split,ns=stamp(x),next_ns=stamp(y),q=q,action=target,window10=j+10<=hi,recovered=j not in edge))
    assert seg;seq.append(seg)
  assert all(layouts.count(k)==len(nums)//3 for k in ('中央','左侧','右侧'))
  sets[split]=seq
 assert seen==set(paths) and sum(not r["recovered"] for v in sets.values() for s in v for r in s)==5492
 return sets
if __name__=='__main__':
 from copy import deepcopy
 for s in range(659):
  a,b=rows('EP-000002')[s:s+2]
  if eligible(a,b):break
 for key in ['ok','slot','time','limit']:
  z=deepcopy(b)
  if key=='ok':z['ok']=False
  if key=='slot':z['slot']+=1
  if key=='time':z['wrist']['camera_ns']+=500000000
  if key=='limit':z['state']['q'][5]=1.58
  assert not eligible(a,z,lim)
 z=deepcopy(b);z['state']['q'][5]=bounds[5][1]+0.001
 assert not eligible(a,z)
 for k,segs in plan().items():print(k,len(segs),sum(map(len,segs)),sum(max(0,len(s)-9) for s in segs))
