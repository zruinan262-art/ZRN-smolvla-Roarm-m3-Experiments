from features import *
import time
while not Path('checkpoints/step-0500/info.json').exists():time.sleep(.5)
time.sleep(3)
hist=[read(p) for p in sorted(Path('checkpoints').glob('*/info.json'))]
raw=lines('logs/metrics.jsonl');assert len(raw)==500
dump('manifests/initial-criterion.json',read('selection.json'))
out=[]
for m in hist:
 v=m['evaluation']
 v['initial_score']=v['score'];v['score']=.2*v['mae']+.15*v['moving']+.25*v['j6']+.2*v['grasp']+.2*v['release']
 out.append(v)
assert len(out)==4
best=min(out[1:],key=lambda x:x['score'])
dump('selection.json',dict(best=best['step'],including_initial=min(out,key=lambda x:x['score'])['step'],history=out,criterion='D 18 fixed: MAE 20%, motion 15%, J6 25%, grasp 20%, release 20%. Emergency 2 hour cap.'))
ann={int(i):v for i,v in read('manifests/train.json').items()}
dump('reports/actual_sampling.json',describe([x['index'] for x in raw],ann))
dump('finished.json',dict(step=500,elapsed=hist[-1]['elapsed'],early_stop=True,reason='2h cap. Last scheduled checkpoint before 800. No restart.',frozen_unchanged=True))
print(best)
