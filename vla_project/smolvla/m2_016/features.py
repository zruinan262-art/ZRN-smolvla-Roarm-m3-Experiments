from audit import *
import random
P=read('../M2-015/phases.json')
stages=['初始静止','接近','闭合','保持','抬升','搬运','张开','撤离']
def phase_record(n):
 src=lines(R/n/'sync.jsonl')
 qs=np.array([v['state']['q'] if v['paired_index'] is not None else [np.nan]*6 for v in src])
 q=np.degrees(qs)
 phases=[0]+[k+1 for k in P[n]['phase']]
 first=next(i for i,x in enumerate(q) if np.isfinite(x).all())
 for j in range(first,len(q)):
  if phases[j]>1 or not np.isfinite(q[j]).all() or abs(q[j]-q[first]).max()>1:break
  phases[j]=0
 return q,phases
def annotations(sp):
 rows=[];windows={};source={}
 for seg in read('manifests/run_plan.json')[sp]:
  ep=seg['episode']
  if ep not in source:source[ep]=phase_record(ep)
  q,ph=source[ep]
  for s in range(seg['start'],seg['end']):
   if s+5<=seg['end']:
    w=q[s:s+6];dv=np.diff(w,axis=0);ps=ph[s+1:s+6]
    clear=any((p==2 and v[5]<=-3) or (p==6 and v[5]>=3) for p,v in zip(ps,dv))
    still=bool(np.max(abs(dv))<=.25)
    label=next((k for k in [6,2,4,5,3,1,7,0] if k in ps),None)
    weight=4.5 if clear else .24 if still else {0:.4,1:1,2:2.1,3:.8,4:2,5:1.4,6:2.4,7:.7}[label]
    windows[len(rows)]=dict(n=ep,slot=s,t=seg['task'],phase=label,steps=ps,still=still,edge=clear,weight=weight)
   rows.append((ep,s))
 return windows
def schedule(train):
 rng=random.Random(8016);used=Counter();seq=[];groups={}
 for i,y in train.items():groups.setdefault(y['t'],{}).setdefault(y['n'],[]).append(i)
 assert len(groups)==6 and all(len(g)==4 for g in groups.values())
 while len(seq)<2000:
  order={t:rng.sample(sorted(g),4) for t,g in groups.items()}
  for j in range(4):
   for t in rng.sample(sorted(groups),6):
    pool=[i for i in groups[t][order[t][j]] if used[i]<4]
    if len(seq)>1750:pool=[i for i in pool if train[i]["edge"] and not used[i]] or pool
    k=rng.choices(pool,weights=[train[i]['weight']/(1+used[i])**2 for i in pool])[0];seq.append(k);used[k]+=1
 return seq[:2000]
def panel(val):
 chosen=[]
 for t in sorted({w['t'] for w in val.values()}):
  a=[i for i,v in val.items() if v['t']==t]
  ix=[a[len(a)//4],a[3*len(a)//4]]
  ix.append(max((i for i in a if i not in ix),key=lambda i:(val[i]['edge'],val[i]['phase']==6,val[i]['weight'])))
  chosen.extend(ix)
 return chosen
def describe(ids,ann):
 return dict(total=len(ids),unique=len(set(ids)),repeat_max=max(Counter(list(ids)).values()),task=Counter(ann[i]['t'] for i in ids),episode=Counter(ann[i]['n'] for i in ids),stage=Counter(stages[ann[i]['phase']] for i in ids),still=sum(ann[i]['still'] for i in ids),clear=sum(ann[i]['edge'] for i in ids))
if __name__=='__main__':
 train=annotations('train');val=annotations('validation');order=schedule(train)
 dump('manifests/sampling.json',dict(candidate=describe(train,train),selected=describe(order,train),order=order,validation=panel(val),validation_counts=describe(panel(val),val)))
 for sp in ['train','validation']:
  dump('manifests/'+sp+'.json',train if sp=='train' else val)
 edges=collections.defaultdict(list)
 for v in csv.DictReader(open('../M2-012/audit/edges.csv',encoding='utf-8-sig')):edges[v['episode']].append(v)
 with open('reports/phases.csv','w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow('示教 任务 划分 阶段 原始配对 未配对 有效边 无效边 静止有效边 缺失 时间异常 URDF 固件 跳变 裁边 J3越限 J4越限 J6越限 五步起点 八步起点 十步起点'.split())
  for n,p in P.items():
   q,ps=phase_record(n);es=edges[n];ok={i for i,v in enumerate(es) if int(v['valid'])}
   for k,stage in enumerate(stages):
    a=[i for i in range(len(q)) if ps[i]==k];r=[i-1 for i in a if i];v=[i for i in r if i in ok]
    c=Counter(reason for i in r for reason in es[i]['reasons'].split('|'))
    w.writerow([n,p['code'],p['split'],stage,sum(np.isfinite(q[i,0]) for i in a),sum(np.isnan(q[i,0]) for i in a),len(v),len(r)-len(v),sum(abs(q[i+1]-q[i]).max()<=.25 for i in v),c['missing'],c['camera']+c['tx']+c['rx'],c['urdf'],c['firmware'],c['jump'],c['trim'],*[sum(str(j) in (es[i]['urdf_axes']+','+es[i]['firmware_axes']).split(',') for i in r) for j in (3,4,6)],*[sum(all(i+x in ok for x in range(h)) for i in v) for h in (5,8,10)]])
 print(describe(order,train))
