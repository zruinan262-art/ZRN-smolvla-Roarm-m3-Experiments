"""021.3 不把未抓取的自主片段当作搬运。按任务在专家接近段做留一轨迹比较。"""
from geometry16 import *
from scipy.spatial import cKDTree
from scipy.stats import wasserstein_distance
from features import stages
def features(q,pos):
 # 使用旋转矩阵前两列，避免欧拉角跳变。速度单位度/秒。
 m=np.array([c.fk(u)['hand_tcp'] for u in q])
 x=m[:,:3,3];gap=[jaw(u)[1]*1000 for u in q]
 return np.column_stack([np.degrees(q),np.degrees(np.diff(q,axis=0,prepend=q[:1]))*5,x*1000,m[:,:3,:2].reshape(len(q),6),gap,(x-pos)*1000])
def sample(x,n=50):return x[np.linspace(0,len(x)-1,n).round().astype(int)]
def W(x,y):return np.array([wasserstein_distance(a,b) for a,b in zip(x.T,y.T)])
def onset(mask,n=5):
 a=np.flatnonzero(np.convolve(mask.astype(int),np.ones(n),'valid')==n) if len(mask)>=n else []
 return int(a[0]) if len(a) else None
experts={t:[] for t in g['tasks']}
for v in read('matched.json'):
 a=np.load('matched/'+v['ep']+'.npz');t=v['task'];i=(int(t)-1)//2
 valid=a['ok'];ids=np.flatnonzero((a['phase']==1)&valid&np.r_[False,valid[:-1]])
 experts[t].append(features(a['ref'],a['pos'][0,i])[ids])
pool=np.vstack([sample(x) for group in experts.values() for x in group])
mu=pool.mean(0);sd=np.maximum(pool.std(0),[2]*6+[5]*6+[10]*3+[.05]*6+[3]+[10]*3)
Z=lambda x:(x-mu)/sd
pc=np.linalg.svd(Z(pool),full_matrices=False)[2][:2].T
projection=lambda x:(Z(x)@pc).round(3).tolist()
stat=dict(mean=mu.tolist(),sd=sd.tolist(),pc=pc.tolist(),var=(np.var(Z(pool)@pc,0)/np.var(Z(pool),0).sum()).tolist(),expert=projection(pool),tasks={},rows=[])
for t,group in experts.items():
 ds=[];ws=[];js=[]
 for j,x in enumerate(group):
  r=Z(np.vstack(group[:j]+group[j+1:]));z=Z(x)
  d,h=cKDTree(r).query(z);ds.extend(sample(d));js.extend(sample(abs(z[:,:6]-r[h,:6])));ws.append(W(z,r))
 thr=float(np.percentile(ds,95));jt=np.percentile(js,95,0)
 stat['tasks'][t]=dict(thr=thr,jt=jt.tolist(),expertW=np.mean(ws,0).tolist())
 r=Z(np.vstack(group));tree=cKDTree(r)
 for v in read('fail16.json')+read('fail18.json'):
  if v['task']!=t:continue
  a=np.load('closed/'+v['id']+'.npz');i=(int(t)-1)//2
  stop=int(round(5*v['contact'])) if v['contact'] else len(a['q'])-1
  x=features(a['q'][:stop+1],a['pos'][:stop+1,i])[1:];z=Z(x)
  d,h=tree.query(z);outside=d>thr;k=onset(outside)
  recovery=onset(~outside[k+5:]) if k!=None else None
  jt0=[onset(col) for col in (abs(z[:,:6]-r[h,:6])>jt).T]
  stat['rows'].append(dict(id=v['id'],task=t,model=v['model'],n=len(x),onset=(k+1)/5 if k!=None else None,recover=(k+6+recovery)/5 if recovery!=None else None,joints=[(j+1)/5 if j!=None else None for j in jt0],outside=outside.mean(),W=W(z,r).tolist(),pca=projection(sample(x,15)),nn=sample(d,30).tolist(),first=d[:min(25,len(d))].mean(),last=d[-25:].mean()))
dump('occupancy.json',stat)
# 真实观测同窗同起点，按预测目标帧阶段比较；五步窗之间不拼接。
a=np.load('../M2-018/predictions/common.npz');masks=a['phases'].flatten();vec={}
for name in ['target','second','best','hold']:
 vec[name]=Z(np.vstack([features(np.vstack([q,y]),balls[(int(t)-1)//2])[1:] for t,q,y in zip(a['task'],a['q'],a[name])]))
out=[]
for name in ['second','best','hold']:
 for j,stage in enumerate(stages):
  b=masks==j
  if not b.any():continue
  x=vec[name][b];r=vec['target'][b]
  out.append(dict(model=name,stage=stage,n=len(x),W=W(x,r).tolist(),mae=(abs(x-r)*sd).mean(0).tolist(),pair=np.linalg.norm(x-r,axis=1).mean()))
dump('phase.json',out)
