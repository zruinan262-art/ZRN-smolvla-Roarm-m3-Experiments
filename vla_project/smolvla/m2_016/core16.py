from core14 import *
import core14 as one
from features import describe
from model_core import noise_for
Z=Path('.');P=Z/'predictions';L=Z/'logs';S=Z/'simulation';C=Path(__file__).parent
steps=[0,100,300,500,1000,1500,2000]
def ck(i):return Path('checkpoints')/('step-%04d'%i)
def load():
 b=model()
 one.restore(b,1000)
 b.policy.config.chunk_size=b.policy.config.n_action_steps=5
 assert b.policy.model.config.chunk_size==5
 return b
def weights(b,i):
 d=ck(i);h=read(d/'info.json')
 assert digestfile(d/'expert.safetensors')==h['sha']
 w=load_file(str(d/'expert.safetensors'));ps=expert(b);assert ps.keys()==w.keys()
 with torch.no_grad():
  for k,p in ps.items():p.copy_(w[k])
 b.policy.eval()
class Data16(Data):
 def __init__(self,sp):
  d=Path('datasets')/sp;self.rows=lines(d/'source.jsonl');self.ids=read(d/'window_starts.json')
  self.q=[];self.a=[];self.x={};self.meta={}
  for y in self.rows:
   ep=y['episode']
   if ep not in self.x:
    self.x[ep]=np.load('../M2-012/cache/'+ep+'.npy',mmap_mode='r');self.meta[ep]=read('../M2-012/cache/'+ep+'.json')
    src=lines(R/ep/'sync.jsonl')
   j=y['slot'];self.q.append(src[j]['state']['q']);self.a.append(src[j+1]['state']['q'])
  self.q=np.float32(self.q);self.a=np.float32(self.a)
 def sample(self,i):
  y=self.rows[i];ep=y['episode']
  assert self.rows[i+4]['segment']==y['segment'] and self.rows[i+4]['slot']==y['slot']+4 and i in self.ids
  return self.x[ep][self.meta[ep][str(y['slot'])][0]],self.q[i],self.a[i:i+5],y['language']
def infer5(b,x,q,l,seed=7014):
 t=time.perf_counter();batch=batch_of(b,x,q,task=l);b.policy.reset()
 noise=torch.randn((1,10,b.policy.config.max_action_dim),generator=torch.Generator().manual_seed(seed))[:,:5].clone()
 a=time.perf_counter()
 with torch.inference_mode():
  y=b.policy.predict_action_chunk(batch,noise=noise);h=time.perf_counter();z=b.post(y.clone())[0].cpu().numpy()
 assert np.isfinite(z).all() and z.shape==(5,6)
 return z,[a-t,h-a,time.perf_counter()-h]
def evaluate(b,d,ids,sp,step):
 a=read('manifests/validation.json');pred=[];target=[];mask=[];states=[];times=[]
 b.policy.eval()
 for i in ids:
  x,q,y,l=d.sample(i);v,dt=infer5(b,x,q,l);pred.append(v);target.append(y);mask.extend(a[str(i)]['steps']);states.append(q);times.append(dt)
 e=np.degrees(np.array(pred)-target).reshape(-1,6)
 mov=abs(np.degrees(np.diff(np.concatenate([np.array(states)[:,None],target],axis=1),axis=1))).max(2).reshape(-1)>.25
 def mae(m):return float(abs(e[m]).mean()) if np.any(m) else None
 met=dict(step=step,mae=float(abs(e).mean()),moving=mae(mov),j6=float(abs(e[:,5]).mean()),grasp=mae(np.isin(mask,[2,3])),release=mae(np.array(mask)==6),closing=mae(np.array(mask)==2))
 met['score']=.5*met['mae']+.3*met['moving']+.2*met['j6']
 x,q,_,l=d.sample(ids[0]);langs=np.array([infer5(b,x,q,g['tasks'][t]['language'])[0] for t in tasks])
 met['lang_spread_deg']=float(np.degrees(langs.std(axis=0)).mean())
 np.savez(P/f'{sp}-{step}.npz',pred=pred,target=target,states=states,ids=ids,times=times,language=langs,seed=7014)
 return met
