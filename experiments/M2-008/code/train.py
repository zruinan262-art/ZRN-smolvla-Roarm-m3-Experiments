from load import *
import math,hashlib,resource,io,random
from PIL import Image
import pyarrow.parquet as pq
from finetune import append

def samples(p):
 d=O.parent/'M2-007'
 assert sha(d/'actions.jsonl')==p['source_sha']
 rows=[json.loads(x) for x in (d/'actions.jsonl').read_text().splitlines()]
 table=pq.read_table(next((d/'DERIVED_ACTION/data').glob('*/*.parquet')))
 assert len(rows)==len(table)==407
 q=np.array(table[STATE].to_pylist(),np.float32); a=np.array(table['action'].to_pylist(),np.float32)
 for j,r in enumerate(rows):
    assert np.array_equal(a[j],np.float32(r['A_rad'])) and np.array_equal(q[j],np.float32(r['q_rad']))
    assert r['episode']==table['episode_index'][j].as_py()
 data={}
 for i in p['train']+p['holdout']:
    assert all(not any(r['target_checks'].values()) and not r['jump_gt_0_2_rad'] and r['episode']==rows[i]['episode'] and r['slot']==rows[i]['slot']+k for k,r in enumerate(rows[i:i+10]))
    im=table[FRONT][i].as_py()['bytes']
    x=np.asarray(Image.open(io.BytesIO(im)).convert('RGB')).copy()
    assert x.shape==(256,256,3)
    data[i]=(x,q[i],a[i:i+10],rows[i]['slot'])
 return data

def probe(b,p,data,i):
 x,q,y,slot=data[i]
 b.policy.eval()
 yhat,key=predict(b,batch_of(b,x,q,task=p['task']),p['probe_seed'])
 assert yhat.shape==(10,6)
 err=yhat-y
 return dict(index=i,slot=slot,seed=p['probe_seed'],noise_sha256=key,state=q.tolist(),target=y.tolist(),prediction=yhat.tolist(),mae=np.abs(err).mean(0).tolist(),rmse=np.sqrt((err**2).mean(0)).tolist(),ranges=np.stack([yhat.min(0),yhat.max(0)],1).tolist(),mean_mae=float(np.abs(err).mean()),overall_rmse=float(np.sqrt((err**2).mean())))
def expert(b):
 return {n:v for n,v in b.policy.named_parameters() if v.requires_grad}
def checkpoint(b,p,opt,sch,data,step,ids):
 folder=O/'checkpoints'/f'step-{step:03d}';folder.mkdir()
 path=folder/'expert.safetensors'
 save_file({n:v.detach().cpu().contiguous() for n,v in expert(b).items()},str(path),metadata={'kind':'DERIVED_ACTION','step':str(step)})
 if step>0:
    torch.save(dict(optimizer=opt.state_dict(),scheduler=sch.state_dict(),rng=torch.get_rng_state()),folder/'optimizer.pt')
 probes={}
 for k,i in ids.items():
    probes[k]=probe(b,p,data,i)
    Image.fromarray(data[i][0]).save(O/'plots'/f'{i}.png')
 info=dict(step=step,expert_sha=sha(path),base_sha=p['base_sha'],kind=p['kind'],config='../../run_config.json',probes=probes)
 put(folder/'result.json',info)
 print('checkpoint',step,[(k,round(v['mean_mae'],5)) for k,v in probes.items()])
 return info
def run(b,p):
 data=samples(p)
 ps=expert(b)
 assert ps and all('.lm_expert.' in k for k in ps)
 frozen={n:v._version for n,v in b.policy.named_parameters() if not v.requires_grad}
 device=b.device;gpu=device=='cuda'
 p.update(base=str(CANDY),base_sha=sha(CANDY/'model.safetensors'),learning_rate=2e-5,max_steps=100,device=device,torch=str(torch.__version__),memory=memory(b.policy),language=p['task'],action_adapter='LOCKED')
 ids={'fit':11,'held':298}
 assert ids['fit'] in p['train'] and ids['held'] in p['holdout']
 p.update(probes=ids)
 put('run_config.json',p)
 opt,sch=optimizers(b,p)
 base=checkpoint(b,p,opt,sch,data,0,ids)
 rng=random.Random(p['seed'])
 initial=list(p['train']);rng.shuffle(initial);initial.remove(ids['fit']);initial.insert(0,ids['fit'])
 order=initial+rng.sample(p['train'],len(p['train']))
 name,v=max(ps.items(),key=lambda t:t[1].numel())
 times=[]
 for step,i in enumerate(order[:100],1):
    t=time.monotonic()
    if gpu:torch.cuda.reset_peak_memory_stats()
    x,q,a,slot=data[i]
    batch=batch_of(b,x,q,task=p['task'],actions=a,pad=[False]*10)
    assert tuple(batch['action'].shape)==(1,10,6) and not batch['action_is_pad'].any()
    assert torch.allclose(b.post(batch['action'].clone())[0].cpu(),torch.tensor(a),atol=2e-5)
    opt.zero_grad(set_to_none=True)
    b.policy.train()
    loss,_=b.policy.forward(batch)
    assert torch.isfinite(loss) and loss.requires_grad
    loss.backward()
    grad=float(torch.nn.utils.clip_grad_norm_(list(ps.values()),1.,error_if_nonfinite=True))
    assert grad>0 and all(z.grad is None for z in b.policy.parameters() if not z.requires_grad)
    before=v.detach().clone()
    lr=opt.param_groups[0]['lr']
    opt.step();sch.step()
    diff=float((v.detach()-before).abs().max())
    assert math.isfinite(diff) and diff>0 and all(z._version==frozen[n] for n,z in b.policy.named_parameters() if n in frozen)
    del before
    dt=time.monotonic()-t;times.append(dt)
    record=dict(step=step,slot=slot,loss=loss.item(),grad_norm=grad,lr=lr,seconds=dt,max_delta=diff,parameter=name,peak_vram_mib=torch.cuda.max_memory_allocated()/2**20 if gpu else None,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    append(O,record)
    print('step',step,round(loss.item(),6),round(grad,5),diff,round(dt,3))
    del loss
    final=step==100 or (step>=10 and not gpu and sum(times)/step>3.0)
    if step in (1,10,50,100) or final:
        opt.zero_grad(set_to_none=True)
        result=checkpoint(b,p,opt,sch,data,step,ids)
        assert result['expert_sha']!=base['expert_sha']
    if final:
        put('finished.json',dict(step=step,device=device,seconds=sum(times),frozen_unchanged=True))
        break
