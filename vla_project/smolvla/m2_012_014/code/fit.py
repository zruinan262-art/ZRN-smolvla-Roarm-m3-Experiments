from core14 import *
import resource
while not Path('audit/check.json').exists():time.sleep(3)
train=Data('train');val=Data('validation')
schedule=order(train);probes=[val.task(t)[len(val.task(t))//2] for t in tasks]
print('loading');b=model(); ps=expert(b); assert ps and all('.lm_expert.' in n for n in ps)
p=dict(base=str(CANDY),base_sha=digestfile(CANDY/'model.safetensors'),seed=8013,device='cpu',max_steps=1000,learning_rate=2e-5,optimizer='M2-008 AdamW cosine 2e-5 to 2e-6 clip 1',memory=memory(b.policy),torch=str(torch.__version__),train=schedule,validation=probes,kind='DERIVED_ACTION',mode='HUMAN_ASSISTED',sampler='shuffle six tasks / uniform episode / 80% moving if available (>0.05 rad from start)',stats=read('train_stats.json'),chunk=10,fps=5,batch_size=1,roi=read('audit/roi.json')['xywh'])
print(p['memory'])
def batch(i,d):
 x,q,a,l=d.sample(i);z=batch_of(b,x,q,task=l,actions=a,pad=[False]*10)
 assert tuple(z['action'].shape)==(1,10,6) and not z['action_is_pad'].any() and torch.allclose(b.post(z['action'].clone())[0].cpu(),torch.tensor(a),atol=2e-5)
 return z
b.policy.eval();losses={};tokens=set()
with torch.no_grad():
 for t in tasks:
  z=batch(train.task(t)[0],train);tokens.add(tuple(z[TOKENS][0].tolist()))
  loss,_=b.policy.forward(z);assert torch.isfinite(loss) and not loss.requires_grad
  losses[t]=loss.item()
assert len(tokens)==6 and all(v.grad is None for v in b.policy.parameters())
put('audit/forward.json',losses);print('forward',losses)
seed_all(8013);opt,sch=optimizers(b,p)
name,v=max(ps.items(),key=lambda t:t[1].numel())
frozen={n:t._version for n,t in b.policy.named_parameters() if not t.requires_grad}
def validate():
 b.policy.eval();st=torch.get_rng_state();torch.manual_seed(7013)
 with torch.no_grad():values=[b.policy.forward(batch(i,val))[0].item() for i in probes]
 torch.set_rng_state(st);return float(np.mean(values))
def save(s):
 d=ck(s);d.mkdir(exist_ok=True)
 assert not (d/'info.json').exists()
 fp=d/'expert.safetensors'
 save_file({k:y.detach().contiguous() for k,y in ps.items()},str(fp),metadata={'step':str(s),'kind':'DERIVED_ACTION'})
 torch.save(dict(opt=opt.state_dict(),sch=sch.state_dict(),rng=torch.get_rng_state(),seed=8013,step=s),d/'resume.pt')
 put(d/'info.json',dict(step=s,sha=digestfile(fp),base=p['base_sha'],validation_loss=vl,elapsed=time.time()-start))
 print('saved',s,time.time()-start)
log=T/'metrics.jsonl'
saved=[i for i in [0,100,300,500,750,1000] if (ck(i)/'info.json').exists()]
if saved:
 s=max(saved);assert read(T/'config.json')==p;restore(b,s);r=torch.load(ck(s)/'resume.pt',map_location='cpu',weights_only=True)
 opt.load_state_dict(r['opt']);sch.load_state_dict(r['sch']);torch.set_rng_state(r['rng']);del r
 vl=read(ck(s)/'info.json')['validation_loss'];start=time.time()-read(ck(s)/'info.json')['elapsed']
 old=lines(log)[:s];log.rename(T/('interrupted-%d.jsonl'%time.time()));log.write_text(''.join(json.dumps(x)+'\n' for x in old))
else:
 put(T/'config.json',p);start=time.time();s=0;vl=validate();save(0)
for step in range(s+1,1001):
 t=time.time();cpu=time.process_time();i=schedule[step-1];z=batch(i,train)
 opt.zero_grad(set_to_none=True);b.policy.train()
 loss,_=b.policy.forward(z)
 assert torch.isfinite(loss) and loss.requires_grad
 loss.backward()
 grad=float(torch.nn.utils.clip_grad_norm_(list(ps.values()),1.,error_if_nonfinite=True))
 assert grad>0 and all(y.grad is None for y in b.policy.parameters() if not y.requires_grad)
 before=v.detach().clone();lr=opt.param_groups[0]['lr'];opt.step();sch.step()
 diff=float((v.detach()-before).abs().max());del before
 assert math.isfinite(diff) and diff>0 and all(y._version==frozen[n] for n,y in b.policy.named_parameters() if n in frozen)
 dt=time.time()-t;pc=(time.process_time()-cpu)/dt*100/os.cpu_count()
 opt.zero_grad(set_to_none=True)
 if step%50==0:vl=validate()
 rec=dict(step=step,loss=loss.item(),grad_norm=grad,lr=lr,max_delta=diff,seconds=dt,wall_time=time.time(),elapsed=time.time()-start,cpu_percent=pc,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,validation_loss=vl,validation_step=step//50*50,index=i,task=train.rows[i]['task'])
 with log.open('a') as f:f.write(json.dumps(rec,allow_nan=False)+'\n')
 if step%10==0 or step==1:print(step,rec['loss'],dt,vl,diff,rec['elapsed'])
 if step in [100,300,500,750,1000]:save(step)
put(T/'finished.json',dict(step=1000,seconds=time.time()-start,frozen_unchanged=True,probe=name))
