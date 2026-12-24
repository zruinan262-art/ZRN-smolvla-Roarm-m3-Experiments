"""021.4/5 端点为五步原始预测的 FK。以随机种子为配对块，场景固定。"""
from sim16 import *
def norm(x):return np.linalg.norm(x,axis=-1)
inputs={v['name']:v for v in read('inputs.json')}
prompts=read('prompts.json');pairs={}
for v in lines('inference.jsonl'):
 key=(v['model'],v['image'],v['prompt'],v['seed'])
 assert key not in pairs
 pairs[key]=v['y']
seeds=sorted({k[-1] for k in pairs if k[0]==18})
seeds=[s for s in seeds if sum(k[-1]==s for k in pairs)==420]
assert len(seeds)>=3
print('complete',seeds)
def mean(x):return float(np.mean(x))
def ci(x):
 # 第一维场景，第二维同一组随机种子。独立重抽两个维度，重采样保留配对。
 rng=np.random.default_rng(2104);a,b=x.shape[:2]
 z=x[rng.integers(a,size=(2000,a,1)),rng.integers(b,size=(2000,1,b))]
 return np.percentile(z.reshape(2000,-1).mean(1),[2.5,97.5]).tolist()
def get(label,prompt='01'):
 names=[f'{i}_{label}' for i in range(38,44)]
 q=np.array([inputs[n]['q'] for n in names])
 p=np.array([[pairs[m,n,prompt,s] for s in seeds] for n in names])
 x=np.array([c.tcp(y) for y in p[:,:,-1].reshape(-1,6)]).reshape(6,len(seeds),3)*1000
 return x,np.array([c.tcp(y) for y in q])[:,None,:]*1000,p
stats=[];details={};effects={}
for m in (16,18):
 b,o,p=get('center');base=balls[0]*1000
 responses=[]
 for name in ['center','left','right','front','back','mask','control','bg','light','blur','view']:
  x,_,pred=get(name);d=np.r_[inputs['38_'+name]['delta'],0];dx=x-b
  rec=dict(model=m,kind='sim',name=name,amp=mean(norm(dx)),spread=mean(x.var(1).sum(-1)),gain=mean(norm(o-base-d)-norm(x-base-d)),extra=mean(norm(b-base-d)-norm(x-base-d)),side=mean(dx[:,:,1]),seed=mean(x.std(1)))
  details[f'{m}_{name}']=x
  if norm(d):
   r=dx@d/(d@d);responses.append(r)
   rec.update(R=mean(r),ci=ci(r),direction=mean(r>0),lateral=mean(norm(dx-r[:,:,None]*d)))
  stats.append(rec)
 r=np.stack(responses,2);effects[m]=r
 stats.append(dict(model=m,kind='sim',name='pooled',R=mean(r),ci=ci(r),direction=mean(r>0)))
 for stage in ['approach','carry']:
  arr=[];paths=[]
  for label in prompts:
   x,o,p=get(stage,label);arr.append(x);paths.append(p)
  x=np.stack(arr,2);paths=np.stack(paths,2)
  details[f'{m}_{stage}']=x
  std=x[:,:,:6].std(2);seed=x[:,:,:6].std(1)
  y=x[:,:,:6,1].reshape(6,len(seeds),3,2)
  side=y[:,:,:,0]-y[:,:,:,1];order=(y[:,:,1]>y[:,:,0])&(y[:,:,0]>y[:,:,2])
  goals=(balls[np.arange(6)//2] if stage=='approach' else baskets[np.arange(6)%2])*1000
  gain=norm(o[:,:,None]-goals)-norm(x[:,:,:6]-goals)
  rec=dict(model=m,kind=stage,name='six',lang=mean(std),seed=mean(seed),color=mean(order),left=mean(side>0),side=mean(side),ci=ci(side),gain=mean(gain),positive=mean(gain>0),color_sd=mean(y.std(2)),color_scene=order.mean((1,2)).tolist(),side_scene=side.mean((1,2)).tolist())
  stats.append(rec)
  for j,label in enumerate(prompts):
   diff=norm(x[:,:,j]-x[:,:,0])
   stats.append(dict(model=m,kind=stage,name=label,amp=mean(diff),ci=ci(diff),degree=mean(abs(np.degrees(paths[:,:,j]-paths[:,:,0]))),gain=mean(gain[:,:,j]) if j<6 else None))
out=dict(seeds=seeds,rows=stats,delta_R=mean(effects[18]-effects[16]),ci=ci(effects[18]-effects[16]))
dump('responses.json',out);np.savez_compressed('endpoints.npz',**details)
for v in stats:
 if v['name'] in ['pooled','six']:print(v)
