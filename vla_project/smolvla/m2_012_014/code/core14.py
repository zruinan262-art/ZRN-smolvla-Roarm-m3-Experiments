from audit import *
import os,sys,time,random
from model_core import local_policy,batch_of,predict,CANDY,memory,torch,STATE,FRONT,TOKENS
from checkpoints import seed_all,optimizers
from safetensors.torch import save_file,load_file
from common import sha as digestfile
T=Path('../M2-013');U=Path('../M2-014');base=Path('lerobot_v3')
def put(p,v):
 p=Path(p);tmp=p.with_suffix('.tmp');dump(tmp,v);tmp.replace(p)
def model():
 seed_all(8013)
 assert digestfile(CANDY/'model.safetensors')==read('../M2-008/run_config.json')['base_sha']
 b=local_policy(CANDY,device='cpu',stats=read('train_stats.json'),expert_only=True,fp32=True)
 c=b.policy.config
 assert c.chunk_size==50 and c is b.policy.model.config
 c.chunk_size=c.n_action_steps=10
 return b
def expert(b):return {n:v for n,v in b.policy.named_parameters() if v.requires_grad}
def ck(i):return T/'checkpoints'/('step-%04d'%i)
def restore(b,i):
 d=ck(i);info=read(d/'info.json')
 assert digestfile(d/'expert.safetensors')==info['sha']
 w=load_file(str(d/'expert.safetensors'));p=expert(b)
 assert p.keys()==w.keys()
 with torch.no_grad():
  for k,v in p.items():v.copy_(w[k])
 b.policy.eval()
class Data:
 def __init__(self,sp):
  d=base/sp;self.rows=lines(d/'source.jsonl');self.ids=read(d/'window_starts.json')
  self.q=[];self.a=[];self.x={};self.meta={}
  for y in self.rows:
   ep=y['episode']
   if ep not in self.x:
    self.x[ep]=np.load('cache/'+ep+'.npy',mmap_mode='r');self.meta[ep]=read('cache/'+ep+'.json')
    src=lines(R/ep/'sync.jsonl')
   j=y['slot'];self.q.append(src[j]['state']['q']);self.a.append(src[j+1]['state']['q'])
  self.q=np.float32(self.q);self.a=np.float32(self.a)
 def sample(self,i):
  y=self.rows[i];ep=y['episode']
  assert self.rows[i+9]['segment']==y['segment']
  return self.x[ep][self.meta[ep][str(y['slot'])][0]],self.q[i],self.a[i:i+10],y['language']
 def task(self,t):return [i for i in self.ids if self.rows[i]['task']==t]
 def motion(self,i):return np.abs(self.a[i:i+10]-self.q[i]).max()>.05
tasks=['%02d'%i for i in range(1,7)]
def order(d):
 rng=random.Random(8013);order=[];pool={}
 for t in tasks:
  group={}
  for i in d.task(t):
   ep=d.rows[i]['episode'];group.setdefault(ep,{True:[],False:[]})[d.motion(i)].append(i)
  pool[t]=group
 while len(order)<1000:
  for t in rng.sample(tasks,6):
   group=pool[t];g=group[rng.choice(sorted(group))];moving=rng.random()<.8
   order.append(rng.choice(g[moving] or g[not moving]))
 return order[:1000]
