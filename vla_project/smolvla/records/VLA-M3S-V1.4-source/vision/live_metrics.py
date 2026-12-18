"""只分析静态存档观测的成对输出，TCP 由假设的模型角计算。"""
from pathlib import Path
import os,sys,json,numpy as np
folder=Path(__file__).resolve().parent
pick=Path('/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-002')
sys.path.insert(0,str(pick))
os.chdir(pick)
from geometry import *
obs=folder.parent/'SMOL-M3S-PREP-001/v1-observation.e3qd4_33'
balls=np.array([sphere(c,[587,749],58) for c in [x,x2]])
def tcp(a):
 return np.array([fk(row)[-1][:3,3] for row in a])
def arr(file):
 return np.array(json.loads(file.read_text())['actions'])
def stats():
 data={}
 for o in ('original','cw90'):
  rows=[]
  for seed in range(20261216,20261219):
   ref=arr(obs/f'probe-{o}-{seed}-left.json')
   base=tcp(ref)
   for region in ['ball','left','right','upper','lower']:
    s=folder/'chunks'/f'live-{o}-{seed}-{region}.json'
    a=arr(s)
    rec=json.loads(s.read_text())
    assert rec['seed']==seed and np.allclose(rec['state'],q)
    z=tcp(a)
    d=np.linalg.norm(z-base,axis=1)
    rows.append(dict(seed=seed,region=region,mae=float(abs(a-ref).mean()),mean_delta_tcp_mm=d.mean(),max_delta_tcp_mm=d.max(),delta_endpoint_mm=d[-1],observed_end_mm=z[-1].tolist(),closest_ball_mm=np.linalg.norm(z[:,None]-balls[None,:],axis=2).min(axis=0).tolist()))
  agg={k:{} for k in ['ball','control']}
  for k in agg:
   part=[r for r in rows if (r['region']=='ball')==(k=='ball')]
   for m in ['mae','mean_delta_tcp_mm','max_delta_tcp_mm','delta_endpoint_mm']:
    v=np.array([r[m] for r in part])
    agg[k][m]=dict(mean=v.mean(),min=v.min(),max=v.max())
  data[o]=dict(pairs=rows,summary=agg)
  print(o,[(k,round(v['mean_delta_tcp_mm']['mean'],3),round(v['mae']['mean'],5)) for k,v in agg.items()])
  print([(r['region'],round(r['mean_delta_tcp_mm'],2)) for r in rows])
 (folder/'live-summary.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':stats()
