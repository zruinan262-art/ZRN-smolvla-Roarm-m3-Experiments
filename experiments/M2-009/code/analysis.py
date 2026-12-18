import numpy as np,json,csv,itertools
from pathlib import Path
def read(f):return json.loads(Path(f).read_bytes())
def save(f,x):Path(f).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2))
o=Path('../M2-008')
p=read(o/'run_config.json')
r=list(map(json.loads,open('../M2-007/actions.jsonl')))
H=p['holdout'];T=p['train'];F=T[::7]
def slots(ids):return {r[i]['slot']+j for i in ids for j in range(11)}
def overlap(ids):return sum(bool(slots([i])&slots([j])) for i,j in itertools.combinations(ids,2))
def edges(ids):return {j for i in ids for j in range(i,i+10)}
assert slots(H).isdisjoint(slots(T)) and not {r[i]['episode'] for i in H}&{r[i]['episode'] for i in T}
for k,name in [('q_rad','observation.state'),('A_rad','action')]:
 x=np.array([r[i][k] for i in sorted(edges(T))])
 for a,v in p['stats'][name].items():assert np.allclose(getattr(x,a)(0),v)
q=read(o/'quarantine.json')
bad=set(q['urdf']+q['firmware'])
rows=set(range(len(r)))
counts=[]
for s in [rows,rows-bad]:
 ids=[i for i in s if set(range(i,i+10))<=s and r[i]['episode']==r[i+9]['episode']]
 counts.append([len(s),len(ids)])
lim=np.array([v['urdf_limits_rad'] for v in read('../M2-007/analysis.json')['axes']])
def ok(i):
 x=np.array(r[i]['q_rad'])
 return ((x>=lim[:,0]-1e-8)&(x<=lim[:,1]+1e-8)).all() and np.rint(x[2]*4096/(2*np.pi))>=0
s={i for i in s if ok(i)}
ids=[i for i in ids if set(range(i,i+10))<=s]
counts.append([len(s),len(ids)])
s={i for i in s if not r[i]['jump_gt_0_2_rad']}
ids=[i for i in ids if set(range(i,i+10))<=s]
counts.append([len(s),len(ids)])
assert sorted(ids)==T+H
audit=dict(counts=counts,slots=p['slot_ranges'],gap_s=(r[min(H)]['time_ns'][1]-r[max(T)+9]['target_time_ns'][1])/1e9,overlaps=[overlap(x) for x in (T,H)],unique=[len(edges(x)) for x in (T,H)],fit_subset=F)
def truth(ids):
 return np.array([[r[j]['A_rad'] for j in range(i,i+10)] for i in ids],np.float32).astype(float)
def baselines(ids):
 x=np.array([r[i]['q_rad'] for i in ids],np.float32).astype(float)
 valid=np.array([i-1 in s and r[i-1]['episode']==r[i]['episode'] for i in ids])
 v=np.array([a-np.float32(r[i-1]['q_rad']) if good else np.zeros(6) for a,i,good in zip(x,ids,valid)])
 return x[:,None,:].repeat(10,1),x[:,None,:]+v[:,None,:]*np.arange(1,11)[None,:,None],valid
Y=truth(H);hold,cv,valid=baselines(H)
audit['fallback_slots']=[r[i]['slot'] for i,k in zip(H,valid) if not k]
still=np.array([[r[j]['still'] for j in range(i,i+10)] for i in H],bool)
assert np.array_equal(still,np.abs(np.degrees(np.diff(np.concatenate([hold[:,:1],Y],axis=1),axis=1))).max(2)<=.25)
def score(e):
 e=e.reshape(-1,6)
 return dict(n=len(e),mae=float(abs(e).mean()),rmse=float((e**2).mean()**.5),axis_mae=abs(e).mean(0).tolist(),axis_rmse=((e**2).mean(0)**.5).tolist())
for n,side in [(0,'before'),(100,'after')]:
 v=read(o/f'plots/held-{n}.json')
 for j,i in enumerate(H):
    z=v[str(i)]
    assert z['index']==i and np.array_equal(z['target'],Y[j]) and np.array_equal(z['state'],hold[j,0]) and z['seed']==7008
 e=np.array([v[str(i)]['prediction'] for i in H])-Y
 for k in ['mae','rmse']:assert abs(score(e)[k]-read(o/'reload.json')[side]['held'][k])<1e-12
assert round(score(hold-Y)['mae'],5)==.06373
print(audit,still.sum(),score(cv-Y)['mae'])
save('audit.json',audit)
def report():
 pred={'保持姿态':hold,'恒速外推':cv}
 ab={};traj=[]
 for n in [0,1,10,50,100]:
    z=read(f'step{n}.json')
    assert z['fit']==F and z['held']==H
    def get(ids):return np.array([z['pred'][str(i)] for i in ids])
    arr=get(H)
    assert np.isfinite(arr).all()
    pred[f'Step {n}']=arr
    traj.append(dict(step=n,fit=score(get(F)-truth(F)),held=score(arr-Y)))
    if z['ab']:
        A=[244,298,347];y=truth(A);full=get(A)
        for mode,v in [('完整输入',full),('灰图',np.array([z['ab']['gray'][str(i)] for i in A])),('均值状态',np.array([z['ab']['mean'][str(i)] for i in A]))]:
            ab[f'{n} · {mode}']=dict(**score(v-y),shift=score(v-full)['mae'],per_window=[score(e)['mae'] for e in v-y])
 groups={'全部':np.ones_like(still),'近静止':still,'运动':~still,'有历史':np.broadcast_to(valid[:,None],still.shape)}
 res={k:{name:score((arr-Y)[mask]) for name,arr in pred.items()} for k,mask in groups.items()}
 for name in pred:
    assert abs(sum(res[g][name]['mae']*res[g][name]['n'] for g in ['近静止','运动'])/110-res['全部'][name]['mae'])<1e-10
 with open('errors.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['DERIVED_ACTION','方案','步数','MAE','RMSE']+[f'J{j}_{m}' for m in ['MAE','RMSE'] for j in range(1,7)])
    for k,d in res.items():
        for name,v in d.items():w.writerow([k,name,v['n'],v['mae'],v['rmse'],*v['axis_mae'],*v['axis_rmse']])
 train=truth(T)
 low=train.min((0,1));high=train.max((0,1))
 err=abs(pred['Step 100']-Y)
 audit['ranges']=[dict(lo=float(low[j]),hi=float(high[j]),loH=float(Y[:,:,j].min()),hiH=float(Y[:,:,j].max()),outside=int(((Y[:,:,j]<low[j])|(Y[:,:,j]>high[j])).sum()),share=float(err[:,:,j].sum()/err.sum())) for j in range(6)]
 traces={}
 for k,ix in p['probes'].items():
    a,b,c=baselines([ix]);traces[k]=dict(hold=a[0].tolist(),cv=b[0].tolist(),valid=bool(c[0]))
 out=dict(windows=[dict(slot=r[i]['slot'],valid=bool(valid[j]),target=Y[j].tolist(),pred={k:v[j].tolist() for k,v in pred.items()}) for j,i in enumerate(H)],kind=p['kind'],audit=audit,groups=res,trajectory=traj,ablation=ab,traces=traces)
 save('results.json',out)
 for k,d in res.items():print(k,[(name,round(v['mae'],5),round(v['rmse'],5)) for name,v in d.items() if name in ['保持姿态','恒速外推','Step 0','Step 100']])
 print([(v['step'],round(v['fit']['mae'],5),round(v['held']['mae'],5)) for v in traj])
 print([(k,round(v['mae'],5),round(v['shift'],5)) for k,v in ab.items()])
if __name__=='__main__':report()
