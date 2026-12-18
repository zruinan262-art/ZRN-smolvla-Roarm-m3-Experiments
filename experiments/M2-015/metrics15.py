from data15 import *
import camera_mock as c
ph=read(B/'phases.json')
stats={}
cache={n:src(n) for n in ph}
def calc(x):
 if not x.size:return None
 return dict(n=len(x),mae=float(abs(x).mean()),rmse=float(np.sqrt((x*x).mean())),axis_mae=abs(x).mean(0).tolist(),bias=x.mean(0).tolist())
for split,tag in [('test','E'),('validation','D')]:
 rows=lines(Path('lerobot_v3')/split/'source.jsonl')
 z=np.load(U/f'{tag}-0.npz');ids=z['ids'];tuned=np.load(U/f'{tag}-1000.npz')
 assert np.array_equal(ids,tuned['ids'])
 target=[];ys=[];speed=[];phase=[];uid=[]
 for i in ids:
  row=rows[i];n=row['episode'];s=row['slot'];q=cache[n][0];target.append(q[s+1:s+11]);ys.append(q[s])
  speed.append(q[s]-q[s-1] if i and rows[i-1]['segment']==row['segment'] else np.zeros(6))
  phase.append(ph[n]['phase'][s:s+10]);uid.append([(n,s+j) for j in range(10)])
 y=np.array(ys)[:,None,:];a=np.array(target);phase=np.array(phase)
 hold=np.repeat(y,10,axis=1);cv=y+np.arange(1,11)[None,:,None]*np.array(speed)[:,None,:]
 still=abs(np.diff(np.concatenate([y,a],axis=1),axis=1)).max(2)<=.25
 groups={'全部':np.ones_like(still),'静止':still,'运动':~still,'接近':phase==0,'抓取':(phase==1)|(phase==2),'闭合':phase==1,'保持':phase==2,'抬升':phase==3,'搬运':phase==4,'释放':phase==5,'撤离':phase==6}
 scores={}
 for k,p in [('hold',hold),('velocity',cv),('0',np.degrees(z['pred'])),('1000',np.degrees(tuned['pred']))]:
  err=p-a;delta=np.diff(np.concatenate([y,p],axis=1),axis=1);m=np.unravel_index(abs(delta).argmax(),delta.shape)
  scores[k]={g:calc(err[mask]) for g,mask in groups.items()}
  assert abs(scores[k]['全部']['mae']-read(U/f'{tag}.json')['metrics'][k]['all']['mae'])<1e-4
  scores[k]['max']=dict(axis=int(m[2]+1),value=float(delta[m]),position=uid[m[0]][m[1]],horizon=int(m[1]+1),maxima=abs(delta).max((0,1)).tolist())
 sample={}
 for k,mask in groups.items():
  pairs=set(uid[i][j] for i,j in zip(*np.where(mask)));sample[k]=[int(mask.sum()),len(pairs),sorted(set(n for n,t in pairs))]
 stats[tag]=dict(scores=scores,coverage=sample)
 print(tag,[(name,sample[name][:2],[round(v[name]['mae'],2) if v[name] else None for v in scores.values()]) for name in groups])
print(stats['E']['scores']['1000']['max'])
def summary(x):
 return np.percentile(x,[0,5,50,95,100]).tolist()
def delta(A):
 d=np.diff(A,axis=0);i,j=np.unravel_index(abs(d).argmax(),d.shape)
 return dict(step=int(i+1),axis=int(j+1),degrees=float(d[i,j]),maxima=abs(d).max(0).tolist())
s=read(U/'sim-full.json')
series=np.degrees([s['rows'][0]['q']]+[q for r in s['rows'] for q in r['pred'][:2]])
geo=read(U/'geometry.json');best=min(geo,key=lambda x:x['center_distance_mm'])
def first(cond):return next((v['step'] for v in geo if cond(v)),None)
tcp=[];anchor=[];ball=np.array([210,3,22])
q,x=cache['EP-000038']
for i,v in enumerate(q):
 if np.isfinite(v).all():
  p=c.tcp(np.radians(v))*1000;tcp.append(p-x[i])
  if 268<=i<=275:anchor.append(p)
diff=np.array(tcp);offset=np.median(diff,axis=0);med=np.median(anchor,axis=0)
stats['geometry']=dict(max_step=delta(series),j6=summary(series[:,5]),nearest=best,xyz_offset=offset.tolist(),xyz_residual=summary(np.linalg.norm(diff-offset,axis=1)),median_grip_tcp=med.tolist(),ball_xy_offset=float(np.linalg.norm((med-ball)[:2])),first_tip_table=first(lambda v:min(v['link5']['z_min_mm'],v['gripper_link']['z_min_mm'])<0),first_tcp_table=first(lambda v:v['tcp_mm'][2]<0),first_sphere=first(lambda v:min(v['link5']['min_vertex_distance_mm'],v['gripper_link']['min_vertex_distance_mm'])<22),first_limit=first(lambda v:np.any((np.radians(series[v['step']])<lim[:,0])|(np.radians(series[v['step']])>lim[:,1]))))
print(stats['geometry'])
stats['events']={}
for start in [268,308]:
 by={'truth':q[start:start+11,5].tolist()}
 for n in [0,1000]:
  m=np.load(U/f'movie-{n}.npz')
  by[str(n)]=[q[start,5]]+np.degrees(m['pred'][list(m['slots']).index(start),:,5]).tolist()
 stats['events'][start]=by
dump(B/'metrics.json',stats)
