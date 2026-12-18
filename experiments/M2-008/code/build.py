from pathlib import Path
import sys,json,base64,math
import numpy as np
O=Path.cwd()
V=Path('/home/robotuser/roarm_ws/vla_project/smolvla')
sys.path.insert(0,str(V/'static_m1/rx05'))
from timeline import Model
def read(p):return json.loads(Path(p).read_bytes())
def emit(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,indent=2))
def image(i):return "data:image/png;base64,"+base64.b64encode((O/f'plots/{i}.png').read_bytes()).decode()
def err(v):
 a=np.array(v['prediction']);y=np.array(v['target']);d=a-y
 assert np.allclose(abs(d).mean(0),v['mae'],atol=1e-6) and np.allclose((d**2).mean(0)**.5,v['rmse'],atol=1e-6)
model=Model(read('../../static/mvp-final-001-20261218T033807Z/one-connection/data/model.json'))
def skeleton(q):
 m=model.fk(q)
 return [[0,0,0]]+[(m[k][:3,3]*1000).round(4).tolist() for k in (*model.NODES,'hand_tcp')]
def make():
 plan=read('run_config.json')
 metrics=[json.loads(l) for l in Path('metrics.jsonl').read_text().splitlines() if l.endswith('}')]
 results=[read(x) for x in sorted(Path('checkpoints').glob('*/result.json'))]
 assert [r['step'] for r in metrics]==list(range(1,len(metrics)+1))
 for ck in results:
    for kind,z in ck['probes'].items():
        err(z)
        b=results[0]['probes'][kind]
        assert all(b[k]==z[k] for k in ['seed','noise_sha256','state','slot','target'])
        z['pred3']=[skeleton(q) for q in z['prediction']]
        z['real3']=[skeleton(q) for q in z['target']]
 reload=read('reload.json') if Path('reload.json').exists() else None
 if reload:
    vals=read("plots/held-0.json")
    hold=np.array([np.array(vals[str(i)]["target"])-vals[str(i)]["state"] for i in plan["holdout"]])
    reload["persistence"]=float(abs(hold).mean())
    reload["unique"]=len(plan["holdout_rows"])
 imgs={k:image(i) for k,i in plan['probes'].items()}
 data=dict(metrics=metrics,results=results,reload=reload,images=imgs,plan=plan)
 html=Path('code/view.html').read_text().replace('/*CHART*/',Path('plots/chart.js').read_text()).replace('/*DATA*/',json.dumps(data,allow_nan=False,ensure_ascii=False).replace('<','\\u003c'))
 Path('index.pending').write_text(html);Path('index.pending').replace('index.html')
 print(len(metrics),len(results),bool(reload))
if __name__=='__main__':make()
