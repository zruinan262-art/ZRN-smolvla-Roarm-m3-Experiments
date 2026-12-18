from load import *
from train import samples,expert,probe
while not (O/'finished.json').exists():time.sleep(2)
p=read(O/'run_config.json')
assert p['base_sha']==sha(CANDY/'model.safetensors')
b,_=load()
data=samples(p)
step=read(O/'finished.json')['step']
def assess(n):
    d=O/f'checkpoints/step-{n:03d}'
    a=read(d/'result.json')
    assert a['expert_sha']==sha(d/'expert.safetensors') and a['base_sha']==p['base_sha']
    weights=load_file(d/'expert.safetensors',device='cpu')
    params=expert(b)
    assert set(weights)==set(params)
    with torch.no_grad():
        for k,x in params.items():
            assert torch.isfinite(weights[k]).all()
            if n==0:assert torch.equal(x.cpu(),weights[k])
            else:x.copy_(weights[k])
    del weights
    vals={};errors={}
    for i in [p['probes']['fit']]+p['holdout']:
        v=probe(b,p,data,i)
        vals[i]=v
        for key,ref in a['probes'].items():
            if ref['index']==i:
                assert v['noise_sha256']==ref['noise_sha256']
                errors[key]=float(abs(np.array(v["prediction"])-np.array(ref["prediction"])).max())
    assert len(errors)==2 and max(errors.values())<1e-5
    yh=np.array([vals[i]['prediction'] for i in p['holdout']])
    y=np.array([vals[i]['target'] for i in p['holdout']])
    err=yh-y
    stats=dict(mae=float(abs(err).mean()),rmse=float((err**2).mean()**.5),joint_mae=abs(err).mean((0,1)).tolist(),
       joint_rmse=np.sqrt((err**2).mean((0,1))).tolist(),ranges=np.stack((yh.min((0,1)),yh.max((0,1))),axis=1).tolist())
    print(n,errors,stats,flush=True)
    put(f'plots/held-{n}.json',vals)
    return dict(checkpoint=n,reload_max_error=errors,held=stats)
put('reload.json',dict(kind=p['kind'],same_trajectory=True,validation_windows=len(p['holdout']),seed=p['probe_seed'],before=assess(0),after=assess(step)))
