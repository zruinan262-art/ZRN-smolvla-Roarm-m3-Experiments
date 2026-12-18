import sys,json,hashlib
from pathlib import Path
import numpy as np
O=Path.cwd()
D=O.parent/'M2-007'
sys.path.insert(0,str(D/'code'))
from data import check,read,records,sha,joint_audit,q,src,slot
check()
r=records(D/'actions.jsonl')
assert len(r)==407
lim=np.array([a['limits_rad'] for a in joint_audit()])
def flags(v):
 a=np.asarray(v)
 return bool(((a<lim[:,0]-1e-8)|(a>lim[:,1]+1e-8)).any()),bool(np.rint(a[2]*4096/(2*np.pi))<0)
def seq(z):
 return all(b["episode"]==a["episode"] and a["to_slot"]==b["slot"] and a["A_rad"]==b["q_rad"] for a,b in zip(z,z[1:]))
assert not seq([r[0],r[2]]) and not seq([r[0],dict(r[1],episode=100)])
u,f=set(),set()
for j,a in enumerate(r):
 assert a['index']==j and not a['commanded'] and a['kind']=='DERIVED_ACTION'
 assert np.array_equal(a['q_rad'],q[src[j]]) and np.array_equal(a['A_rad'],q[src[j]+1])
 assert a['slot']==slot[src[j]] and a['to_slot']==a['slot']+1
 assert all(150<=t<=250 for t in (np.subtract(a['target_time_ns'],a['time_ns'])/1e6))
 assert flags(a['A_rad'])==tuple(bool(a['target_checks'][key]) for key in ['urdf_out_axes','firmware_clip_axes'])
 if flags(a['A_rad'])[0]:u.add(j)
 if flags(a['A_rad'])[1]:f.add(j)
reject=u|f
assert (len(u),len(f),len(u&f))==(45,4,0)
clean=[a for a in r if a['index'] not in reject]
strict=[a for a in clean if not any(flags(a['q_rad'])) and np.max(np.abs(a['C_rad']))<=.20]
def windows(data,h):
 return [a['index'] for i,a in enumerate(data) if i+h<=len(data) and seq(data[i:i+h])]
counts={k:{h:len(windows(rows,h)) for h in [1,5,10,50]} for k,rows in [('original',r),('clean',clean),('strict',strict)]}
ids=windows(strict,10)
assert len(ids)==77
train=[j for j in ids if r[j]['slot']<291]
val=[j for j in ids if r[j]['slot']>=291]
def used(js):return sorted({i for j in js for i in range(j,j+10)})
def slots(js):return {r[i]['slot']+k for i in used(js) for k in [0,1]}
assert max(slots(train))<min(slots(val)) and not ({r[i]['episode'] for i in train}&{r[i]['episode'] for i in val})
stats={}
for k,key in [('observation.state','q_rad'),('action','A_rad')]:
 a=np.array([r[i][key] for i in used(train)])
 stats[k]={n:getattr(a,n)(0).tolist() for n in ['mean','std','min','max']}
 assert min(stats[k]['std'])>1e-7
def store(name,x):
 tmp=O/(name+'.tmp');tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False));tmp.replace(O/name)
store('quarantine.json',dict(urdf=sorted(u),firmware=sorted(f),overlap=sorted(u&f),records=[r[i] for i in sorted(reject)]))
store('clean.json',clean)
plan=dict(kind='DERIVED_ACTION',source_sha=sha(D/'actions.jsonl'),counts=counts,train=train,holdout=val,stats=stats,
 task="Move the unloaded robot arm slowly by hand through the demonstrated poses.",seed=8008,probe_seed=7008,chunk_size=10,fps=5,batch_size=1,training_rows=used(train),holdout_rows=used(val),slot_ranges=[[min(slots(js)),max(slots(js))] for js in [train,val]],independent_validation=False,hardware_approved=False)
store('plan.json',plan)
print(counts,len(train),len(val),plan['slot_ranges'],stats['action']['std'])
