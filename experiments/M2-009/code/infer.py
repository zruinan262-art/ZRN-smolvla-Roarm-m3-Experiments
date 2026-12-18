from load import *
from train import samples,expert,probe
N=O.parent/'M2-009'
p=read(O/'run_config.json')
assert p['base_sha']==sha(CANDY/'model.safetensors')
b,_=load()
data=samples(p)
fit=p['train'][::7]
held=p['holdout']
abl=[244,298,347]
assert set(abl)<=set(held)
b.policy.eval()
def run(i,mode='full'):
 x,q,a,s=data[i]
 if mode=='gray':x=np.full_like(x,128)
 if mode=='mean':q=np.asarray(p['stats']['observation.state']['mean'],np.float32)
 v=probe(b,p,{i:(x,q,a,s)},i)
 assert v['noise_sha256']==ref['noise_sha256']
 return v['prediction']
with torch.no_grad():
 for n in (0,1,10,50,100):
    d=O/f'checkpoints/step-{n:03d}'
    a=read(d/'result.json')
    ref=a['probes']['held']
    assert a['base_sha']==p['base_sha'] and a['step']==n
    if n:
        assert a['expert_sha']==sha(d/'expert.safetensors')
        weights=load_file(d/'expert.safetensors',device='cpu')
        params=expert(b)
        assert set(weights)==set(params)
        for k,x in params.items():x.copy_(weights[k])
        del weights
    old=read(O/f'plots/held-{n}.json') if n in [0,100] else {}
    old.update({str(v['index']):v for v in a['probes'].values()})
    out={}
    for i in held+fit:
        out[i]=old[str(i)]['prediction'] if str(i) in old else run(i)
    assert np.max(np.abs(np.subtract(run(298),ref['prediction'])))<1e-5
    ab={mode:{i:run(i,mode) for i in abl} for mode in ['gray','mean']} if n in (0,100) else {}
    put(N/f'step{n}.json',dict(kind=p['kind'],fit=fit,held=held,pred=out,ab=ab))
    print(n,len(out),flush=True)
