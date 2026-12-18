from core14 import *
from model_core import noise_for
from PIL import Image
import subprocess
steps=[0,100,300,500,750,1000]
seed=7014
def infer(b,x,q,l,seed=seed):
 t=time.perf_counter();batch=batch_of(b,x,q,task=l)
 b.policy.reset();noise,h=noise_for(b,seed);t1=time.perf_counter()
 with torch.inference_mode():
  raw=b.policy.predict_action_chunk(batch,noise=noise.clone());t2=time.perf_counter()
  y=b.post(raw.clone())[0].cpu().numpy()
 assert y.shape==(10,6) and np.isfinite(y).all()
 return y,[t1-t,t2-t1,time.perf_counter()-t2]
def subset(d):return [d.task(t)[int(len(d.task(t))*r/6)] for t in tasks for r in [1,3,5]]
def evaluate(b,d,ids,prefix,n):
 f=U/f'{prefix}-{n}.npz'
 if f.exists():
  m=np.load(f);assert np.array_equal(m['ids'],ids)
  return m['pred']
 restore(b,n);out=[];times=[];cache={}
 if prefix=='E':
  f18=np.load(U/f'E18-{n}.npz')
  cache={int(k):(p,t) for k,p,t in zip(f18['ids'],f18['pred'],f18['times'])}
 partial=U/f'{prefix}-{n}-progress.npz'
 if partial.exists():
  state=np.load(partial);cache.update({int(k):(y,t) for k,y,t in zip(state['ids'],state['pred'],state['times'])})
 for j,i in enumerate(ids):
  x,q,a,l=d.sample(i)
  y,dt=cache[i] if i in cache else infer(b,x,q,l)
  out.append(y);times.append(dt)
  if j%20==0:
   print(prefix,n,j,sum(dt))
   if prefix=='E':
    np.savez(U/'progress-next.npz',pred=out,times=times,ids=ids[:len(out)])
    (U/'progress-next.npz').replace(partial)
  if j==0:
   ref,key=predict(b,batch_of(b,x,q,task=l),seed)
   assert np.allclose(ref,y,atol=1e-6)
 np.savez(f,pred=out,times=times,ids=ids,seed=seed,noise_hash=key)
 return np.array(out)
def baselines(d,ids):
 q=d.q[ids];prev=np.array([i>0 and d.rows[i-1]['segment']==d.rows[i]['segment'] for i in ids])
 v=(q-d.q[np.array(ids)-1])*prev[:,None]
 return dict(hold=np.repeat(q[:,None],10,1),velocity=q[:,None]+v[:,None]*np.arange(1,11)[None,:,None]),int((~prev).sum())
def truth(d,ids):return np.array([d.a[i:i+10] for i in ids])
def score(d,ids,pred):
 a=truth(d,ids);q=d.q[ids,None,:];e=np.degrees(pred-a)
 delta=lambda z:np.diff(np.concatenate([q,z],1),axis=1)
 still=abs(np.degrees(delta(a))).max(2)<=.25
 def stats(x):
  x=x.reshape(-1,6).astype(float)
  if not len(x):return None
  return dict(n=len(x),mae=float(abs(x).mean()),rmse=float(np.sqrt((x*x).mean())),axis_mae=abs(x).mean(0).tolist(),axis_rmse=np.sqrt((x*x).mean(0)).tolist())
 grip=np.degrees(a-q)[:,:,5];mask=abs(grip)>1
 return dict(all=stats(e),moving=stats(e[~still]),still=stats(e[still]),horizon=[stats(e[:,k]) for k in range(10)],tasks={k:stats(e[[d.rows[i]['task']==k for i in ids]]) for k in tasks},ranges=np.degrees([pred.min((0,1)),pred.max((0,1))]).tolist(),jump=int((abs(delta(pred)).max(2)>.2).sum()),urdf=int(((pred<lim[:,0])|(pred>lim[:,1])).any(2).sum()),grip_n=int(mask.sum()),grip_dir=float((np.sign(grip[mask])==np.sign((pred-q)[:,:,5][mask])).mean()) if mask.any() else None)
def group(b,d,ids,prefix,choices):
 preds,fall=baselines(d,ids);met={k:score(d,ids,v) for k,v in preds.items()};tm={}
 for n in choices:
  y=evaluate(b,d,ids,prefix,n)
  met[str(n)]=score(d,ids,y);tm[str(n)]=np.load(U/f'{prefix}-{n}.npz')['times'].mean(0).tolist()
  print(prefix,n,met[str(n)]['all']['mae'])
 put(U/f'{prefix}.json',dict(metrics=met,timing=tm,ids=ids,cv_fallback=fall,units='degrees / seconds',seed=seed))
 return met
def raw(ep):
 return lines(R/ep/'sync.jsonl'),np.load('cache/'+ep+'.npy',mmap_mode='r'),read('cache/'+ep+'.json'),read(R/ep/'task.json')['language']
def transfer(b,n,ep,slots,prefix):
 f=U/f'{prefix}-{n}.npz'
 if f.exists():return
 r,x,m,l=raw(ep);restore(b,n) if n or prefix!='preview' else None;ys=[];dt=[]
 for j,i in enumerate(slots):
  y,t=infer(b,x[m[str(i)][0]],r[i]['state']['q'],l);ys.append(y);dt.append(t)
  if j%30==0:print(prefix,n,j,sum(t))
 np.savez(f,slots=slots,pred=ys,times=dt,seed=seed)
def sim(b,n):
 restore(b,n)
 r,x,m,l=raw('EP-000038');q=r[0]['state']['q'];sim=[]
 proc=subprocess.Popen(['bash','native.sh','code/world.py','loop'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 try:
  for k in range(15):
   print(json.dumps(q),file=proc.stdin,flush=True);v=json.loads(proc.stdout.readline());assert v['i']==k
   image=np.asarray(Image.open(U/'visual'/f'sim{k:03}.png').convert('RGB'))
   y,t=infer(b,image,q,l,seed+k)
   sim.append(dict(q=q,tcp=v['tcp'],pred=y.tolist(),seed=seed+k,timing=t))
   q=y[1].tolist()
 finally:
  proc.stdin.close();proc.wait()
 put(U/'sim.json',dict(step=n,episode='EP-000038',feedback='ideal q every two predictions, synthetic camera, rigid static objects, no contact model',rows=sim))
def language(b,n):
 restore(b,n);ep='EP-000038';r,x,m,l=raw(ep);slots=read('audit/stages.json')[ep]['slots'];result={}
 for key,slot in [('approach',slots[1]-25),('carry',slots[3])]:
  i=min(map(int,m),key=lambda j:abs(j-slot));q=r[i]['state']['q']
  pred=[[infer(b,x[m[str(i)][0]],q,g['tasks'][t]['language'],s)[0].tolist() for t in tasks] for s in [7014,7015,7016]]
  result[key]=dict(slot=i,q=q,pred=pred,seeds=[7014,7015,7016])
 put(U/'language.json',result)
if __name__=='__main__':
 b=model()
 if 'preview' in sys.argv:
  torch.set_num_threads(2)
  for n in [0,100]:
   transfer(b,n,'EP-000031',[0],'preview')
  sys.exit()
 d=Data('validation');v=group(b,d,subset(d),'D',steps)
 best=min(steps[1:],key=lambda n:v[str(n)]['all']['mae'])
 put(U/'selection.json',dict(best=best,criterion='D 18 fixed windows, minimum all-step joint MAE, fine-tuned steps only',including_base=min(steps,key=lambda n:v[str(n)]['all']['mae']),E='all 352 for baseline, base, best, final; common 18-window panel for all steps'))
 e=Data('test')
 for n in [0,best]:transfer(b,n,'EP-000038',[0],'initial')
 sim(b,best);language(b,best)
 group(b,e,subset(e),'E18',steps)
 subprocess.run(['bash','native.sh','code/gallery.py'],check=True)
 ep='EP-000038';r,x,m,l=raw(ep)
 slots=[i for a,z in runs(map(int,m)) for i in range(a,z-1,10)]
 for n in [0,best]:transfer(b,n,ep,slots,'movie')

 group(b,e,e.ids,'E',sorted({0,best,1000}))
