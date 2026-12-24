from core16 import *
import resource
from scoreD import ranking
steps=list(range(0,3601,200))
prev=Path('../M2-016/checkpoints/step-0800')
while not Path('manifests/check.json').exists():time.sleep(4)
plan=read('manifests/sampling.json')
tr=Data16('train');dv=Data16('validation');order=plan['order'];ids=plan['validation']
ann={int(i):v for i,v in read('manifests/train.json').items()}
assert tr.ids==list(ann) and all(tr.rows[i]['episode']==v['n'] and tr.rows[i]['slot']==v['slot'] for i,v in ann.items())
assert set(order)<=set(tr.ids) and set(ids)<=set(dv.ids)
print('Loading');b=model();b.policy.config.chunk_size=b.policy.config.n_action_steps=5
assert digestfile(prev/'expert.safetensors')==read(prev/'info.json')['sha']
w=load_file(str(prev/'expert.safetensors'));assert w.keys()==expert(b).keys()
with torch.no_grad():
 for k,v in expert(b).items():v.copy_(w[k])
del w
ps=expert(b);assert ps and all('.lm_expert.' in n for n in ps)
p=dict(base=str(CANDY),base_sha=read('../M2-013/config.json')['base_sha'],init=read(prev/'info.json')['sha'],learning_rate=2e-6,max_steps=3600,optimizer='AdamW, M2-008, cosine 2e-6 -> 2e-7, clip 1, restart moments',seed=8018,noise=7014,device='cpu',dtype='float32',batch_size=1,chunk=5,fps=5,steps=steps,train=order,validation=ids,stats=read('train_stats.json'),scope='Round1 ABC reference normalization fixed for continuation',roi=read('../M2-012/audit/roi.json')['xywh'],labels=['HUMAN_ASSISTED','DERIVED_ACTION'],torch=str(torch.__version__),trainable=sum(v.numel() for v in ps.values()),criterion='D 18 fixed windows scoreD dynamic.json, min among updated models; report initial too',stop='4 scores >105% of best from step 1000 or train budget')
def batch(i,d):
 x,q,y,l=d.sample(i);z=batch_of(b,x,q,task=l,actions=y,pad=[False]*5)
 assert z['action'].shape==(1,5,6) and not z['action_is_pad'].any() and torch.allclose(b.post(z['action'].clone())[0].cpu(),torch.tensor(y),atol=2e-5)
 return z
def validate():
 st=torch.get_rng_state();torch.manual_seed(7016);b.policy.eval()
 with torch.no_grad():vl=float(np.mean([b.policy.forward(batch(i,dv))[0].item() for i in ids]))
 torch.set_rng_state(st);assert math.isfinite(vl)
 return vl
def save(s):
 d=ck(s);d.mkdir(exist_ok=True);fp=d/'expert.safetensors'
 assert not (d/'info.json').exists()
 save_file({k:y.detach().contiguous() for k,y in ps.items()},str(fp),metadata={'step':str(s),'kind':'DERIVED_ACTION','round':'3'})
 torch.save(dict(opt=opt.state_dict(),sch=sch.state_dict(),rng=torch.get_rng_state(),step=s),d/'resume.pt')
 st=torch.get_rng_state();met=evaluate(b,dv,ids,'D',s);torch.set_rng_state(st)
 info=dict(step=s,sha=digestfile(fp),base=p['base_sha'],validation_loss=vl,elapsed=time.time()-start,**{'evaluation':met})
 put(d/'info.json',info);print('saved',s,met)
def rank():
 if not step:return False
 r=ranking();put('selection.json',r)
 # 连续四次明显退化才早停
 h=r['history'];low=min(x['score'] for x in h)
 return (step>=1000 and all(x['score']>1.05*low for x in h[-4:])) or time.time()>read("manifests/goal.json")["train_stop"]
log=L/'metrics.jsonl'
seed_all(8018);opt,sch=optimizers(b,p)
saved=[i for i in steps if (ck(i)/'info.json').exists()]
if saved:
 s=max(saved);assert read('config.json')==p;weights(b,s)
 state=torch.load(ck(s)/'resume.pt',map_location='cpu',weights_only=True)
 opt.load_state_dict(state['opt']);sch.load_state_dict(state['sch']);torch.set_rng_state(state['rng']);del state
 vl=read(ck(s)/'info.json')['validation_loss'];start=time.time()-read(ck(s)/'info.json')['elapsed']
 if log.exists():
  old=lines(log)[:s];log.rename(L/('interrupted-%d.jsonl'%time.time()));log.write_text(''.join(json.dumps(x)+'\n' for x in old))
else:
 put('config.json',p);seed_all(8018)
 start=time.time();s=0;vl=validate();save(0)
name,v=max(ps.items(),key=lambda t:t[1].numel())
frozen={n:t._version for n,t in b.policy.named_parameters() if not t.requires_grad}
step=s;stop=rank() or time.time()>read("manifests/goal.json")["train_stop"]
for step in ([] if stop else range(s+1,3601)):
 t=time.time();cpu=time.process_time();i=order[step-1];z=batch(i,tr)
 opt.zero_grad(set_to_none=True);b.policy.train()
 # 官方逐元素流匹配损失，仅在训练中调整轴权重
 original=b.policy.model.forward
 def weighted(*args,**kw):
  raw=original(*args,**kw)
  assert raw.shape[1]==5
  scale=torch.ones_like(raw)
  scale[:,:,:6]=raw.new_tensor([1,1,1.2,1.2,1,1.5])
  for j,ph in enumerate(ann[i]['steps']):
   if ph in (2,6):scale[:,j,5]=2.6
  return raw*scale/scale[:,:,:6].mean()
 b.policy.model.forward=weighted
 try:loss,_=b.policy.forward(z)
 finally:b.policy.model.forward=original
 assert torch.isfinite(loss) and loss.requires_grad
 loss.backward()
 grad=float(torch.nn.utils.clip_grad_norm_(list(ps.values()),1.,error_if_nonfinite=True))
 assert grad>0 and all(y.grad is None for y in b.policy.parameters() if not y.requires_grad)
 before=v.detach().clone();lr=opt.param_groups[0]['lr'];opt.step();sch.step()
 diff=float((v.detach()-before).abs().max());del before
 assert math.isfinite(diff) and diff>0 and all(y._version==frozen[n] for n,y in b.policy.named_parameters() if n in frozen)
 dt=time.time()-t;pc=(time.process_time()-cpu)/dt*100/os.cpu_count()
 opt.zero_grad(set_to_none=True)
 if step in steps:vl=validate()
 rec=dict(step=step,loss=loss.item(),grad_norm=grad,lr=lr,max_delta=diff,seconds=dt,wall_time=time.time(),elapsed=time.time()-start,cpu_percent=pc,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,validation_loss=vl,validation_step=max(k for k in steps if k<=step),index=i,task=tr.rows[i]['task'],phase=ann[i]['phase'])
 with log.open('a') as f:f.write(json.dumps(rec,allow_nan=False)+'\n')
 if step%20==0 or step==1:print(step,rec['loss'],dt,vl,diff,rec['elapsed'])
 if step in steps:
  save(step);stop=rank()
  if stop:break
put('reports/actual_sampling.json',describe(order[:step],ann))
put('finished.json',dict(step=step,elapsed=time.time()-start,early_stop=stop,probe=name,frozen_unchanged=True))
