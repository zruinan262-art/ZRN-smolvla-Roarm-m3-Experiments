from audit import *
from common import FRONT,STATE
from lerobot.datasets.lerobot_dataset import LeRobotDataset
import time
seen=set();report={}
for sp in splits:
 d=Path('datasets')/sp
 while not (d/'provenance.json').exists(): time.sleep(2)
 m=read(d/'provenance.json'); ids=set(read(d/'window_starts.json'));rows=lines(d/'source.jsonl')
 ds=LeRobotDataset(m['repo_id'],root=d.resolve(),delta_timestamps={'action':[j/5 for j in range(5)]})
 assert ds.fps==5 and ds.meta.info['codebase_version']=='v3.0' and len(ds)==len(rows)
 last=None;Q=[];A=[];tasks=Counter()
 for i,y in enumerate(rows):
  if last!=y['episode']:
   last=y['episode'];raw=lines(R/last/'sync.jsonl');task=read(R/last/'task.json')
  a=ds[i];j=y['slot']
  assert a['task']==task['language']==y['language'] and int(a['episode_index'])==y['segment']
  x=np.rint(a[FRONT].numpy().transpose(1,2,0)*255).astype('uint8')
  h=hashlib.sha256(x.tobytes()).hexdigest()
  assert h==y['rgb_sha256'] and h not in seen;seen.add(h)
  Q.append(np.float32(raw[j]['state']['q']));A.append(np.float32(raw[j+1]['state']['q']))
  assert np.array_equal(a[STATE].numpy(),Q[-1]) and np.array_equal(a['action'][0].numpy(),A[-1])
  assert (i in ids)==(not bool(a['action_is_pad'].any()))
  if i in ids:
   assert np.array_equal(a['action'].numpy(),np.float32([v['state']['q'] for v in raw[j+1:j+6]]))
   tasks[y['task']]+=1
 assert len(tasks)==6 and sum(tasks.values())==m['windows']
 report[sp]=dict(rows=len(rows),windows=len(ids),tasks=tasks)
 if sp=='train':
  stats={k:{f:getattr(np.array(v,dtype=float),f)(0).tolist() for f in ['mean','std','min','max']} for k,v in [(STATE,Q),('action',A)]}
  print(stats);dump('manifests/new_stats.json',stats)
 print(sp,report[sp])
dump('manifests/check.json',report)
