import sys,base64,contextlib
from core16 import *
import core16
with contextlib.redirect_stdout(sys.stderr):
 b=model();b.policy.config.chunk_size=b.policy.config.n_action_steps=5
last=None
for line in sys.stdin:
 r=json.loads(line)
 with contextlib.redirect_stdout(sys.stderr):
  mid=r['model'];step={16:800,18:600}[mid]
  if mid!=last:
   root=Path(f'../M2-0{mid}');core16.ck=lambda i:root/'checkpoints'/f'step-{i:04}';weights(b,step);last=mid
  x=np.frombuffer(base64.b64decode(r['image']),np.uint8).reshape(256,256,3).copy()
  y,t=infer5(b,x,np.float32(r['q']),r['language'],r['seed'])
 print('RESULT',json.dumps(dict(action=y.tolist(),elapsed=sum(t))),flush=True)
