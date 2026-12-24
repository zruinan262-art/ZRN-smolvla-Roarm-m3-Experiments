import current as cur
from params import *
import shutil,json
folder=Path('height_scan')
heights=range(130,137)
splits={r['ep']:r['split'] for r in csv.DictReader(open(root/'episodes.csv',encoding='utf-8-sig')) if r['test']=='0'}
def path(h):return folder/f'H{h}' if h!=134 else Path('current')
def run(pair):
 h,d=pair
 cur.out=path(h)
 cur.mm['shoulder']=h
 cur.run(d)
def collect(h,split):
 rows=[]
 for d in meta:
  ep=d['ep']
  if splits[ep]!=split:continue
  p=path(h)/'TEST-7'/ep
  j=read(p.with_suffix('.json'))
  with np.load(p.with_suffix('.npz')) as a:
   assert np.array_equal(a['block'][1:]&1,(a['guard_mm'][1:]<.1)|(a['bullet_mm'][1:]>0))
   assert np.count_nonzero(a['block']&1)==j['blocked'] and np.isfinite(a['q']).all()
  rows.append(dict(H=h,split=split,ep=ep,**{k:j[k] for k in ['blocked','closed','closed_total','success']}))
 return rows
def aggregate(rows):
 return {k:sum(int(j[k]) for j in rows) for k in ['blocked','closed','closed_total','success']}
if __name__=='__main__':
 folder.mkdir(exist_ok=True)
 assert cur.mm['shoulder']==134 and cur.mm['plate_bottom']==3
 jobs=[]
 for h in heights:
  if h==134:continue
  cache=path(h)/'cache';cache.mkdir(exist_ok=True,parents=True)
  if not (cache/'r22.5.so').exists():shutil.copy2(root/'cache/r22.5.so',cache)
  for d in meta:
   if not (path(h)/'TEST-7'/(d['ep']+'.json')).exists():jobs.append((h,d))
 with Pool(6) as pool:
  for phase in ['validation','train','test']:
   pool.map(run,[j for j in jobs if splits[j[1]['ep']]==phase],chunksize=1)
   if phase=='validation':
    val={h:aggregate(collect(h,phase)) for h in heights}
    chosen=min(heights,key=lambda h:(val[h]['blocked'],val[h]['closed'],abs(h-134)))
    (folder/'selection.json').write_text(json.dumps(dict(validation=val,chosen=chosen),indent=2))
    print('validation',chosen,val,flush=True)
 rows=[];summary=[]
 for h in heights:
  batch=[j for s in ['train','validation','test'] for j in collect(h,s)]
  rows+=batch
  assert len(batch)==12 and aggregate(batch)['closed_total']==123
  summary.append(dict(H=h,**aggregate(batch),**{s:aggregate([r for r in batch if r['split']==s])['blocked'] for s in ['train','validation','test']}))
  print(summary[-1])
 for name,items in [('episodes',rows),('summary',summary)]:
  with open(folder/(name+'.csv'),'w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=items[0].keys());w.writeheader();w.writerows(items)
 assert aggregate([r for r in rows if r['H']==chosen])['blocked']==min(j['blocked'] for j in summary)
 config=read('current/config.json')
 config.update(status='HYPOTHETICAL_OFFLINE_ONLY',source='130–136 mm, 1 mm step. Minimum validation table blocks, then closure blocks, then distance to 134. Not a measurement.',previous='current/config.json',results=str(path(chosen)/'TEST-7'))
 config.pop('prior_same_shoulder')
 config['mm']['shoulder']=chosen
 (folder/'candidate.json').write_text(json.dumps(config,indent=2))
 shutil.copy2(__file__,folder)
