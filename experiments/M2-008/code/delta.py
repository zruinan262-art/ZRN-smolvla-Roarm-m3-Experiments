from pathlib import Path
import json,numpy as np,time
def get(i):
 p=Path(f'checkpoints/step-{i:03d}/expert.safetensors')
 with p.open('rb') as f:
  n=int.from_bytes(f.read(8),'little')
  h=json.loads(f.read(n));h.pop('__metadata__',None)
 assert all(v['dtype']=='F32' for v in h.values())
 return h,np.memmap(p,mode='r',offset=8+n,dtype='<f4')
h,a=get(0)
assert a.size==98245840
out={}
for i in [1,100]:
 if i==100:
  while not Path('finished.json').exists():time.sleep(2)
 k,b=get(i)
 assert h==k
 n=l=m=0
 for t in range(0,len(a),1000000):
  d=b[t:t+1000000].astype(float)-a[t:t+1000000]
  n+=int(np.count_nonzero(d));l+=float((d*d).sum());m=max(m,float(abs(d).max()))
 assert n and np.isfinite(l)
 out[i]=dict(changed=n,total=a.size,l2=l**.5,max_abs=m)
 print(out[i],flush=True)
Path('delta.json').write_text(json.dumps(out,indent=2))
