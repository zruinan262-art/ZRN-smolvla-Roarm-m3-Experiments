from pathlib import Path
import sys,os,json,time
sys.path.insert(0,'/home/robotuser/roarm_ws/vla_project/smolvla/offline_prep')
from monitor import EventFileWriter,Summary,Event,EventAccumulator
w=EventFileWriter('tensorboard')
tags={'loss':'train/loss','lr':'train/lr','grad_norm':'train/grad_norm','seconds':'system/step_seconds','peak_rss_mib':'system/peak_rss_mib','max_delta':'expert/max_delta','cpu_percent':'system/cpu_percent','validation_loss':'validation/loss'}
last=500
for _ in range(18000):
 f=Path('logs/metrics.jsonl')
 if f.exists():
    for l in f.read_text().splitlines(keepends=True):
        if not l.endswith('\n'):continue
        r=json.loads(l)
        if r['step']<=last:continue
        last=r['step']
        w.add_event(Event(step=last,wall_time=r['wall_time'],summary=Summary(value=[Summary.Value(tag=t,simple_value=r[k]) for k,t in tags.items() if r[k]!=None])))
        w.flush()
    if Path('finished.json').exists() and json.load(open('finished.json'))['step']==last:break
 if Path('logs/stop_monitor').exists():break
 time.sleep(1)
w.close()
a=EventAccumulator('tensorboard');a.Reload()
print(last,a.Tags()['scalars'])
assert last and len(a.Scalars('train/loss'))==last
