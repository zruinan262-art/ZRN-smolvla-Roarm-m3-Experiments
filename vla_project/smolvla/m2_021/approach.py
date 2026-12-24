"""D 只使用纯接近窗口。同一 D 布局红蓝绿的球位代理。"""
from sim16 import *
out=[]
for v in read('pareto.json'):
 root=Path(f"../M2-0{v['model']}");a=np.load(root/f"predictions/D-{v['step']}.npz")
 ann=read(root/'manifests/validation.json');rows=[]
 for i,j in enumerate(a['ids']):
  w=ann[str(j)]
  if set(w['steps'])!={1}:continue
  t=w['t'];pos=balls[[1,2,0][(int(t)-1)//2]]
  def dist(q):return np.linalg.norm(c.tcp(q)-pos)*1000
  start=dist(a['states'][i]);y=a['pred'][i];target=a['target'][i]
  rows.append(dict(task=t,id=int(j),gain=start-dist(y[-1]),expert=start-dist(target[-1]),mm=np.mean([np.linalg.norm(c.tcp(x)-c.tcp(z))*1000 for x,z in zip(y,target)])))
 v.update(approach=rows,gain=np.mean([z['gain'] for z in rows]),tcp_error=np.mean([z['mm'] for z in rows]),toward=sum(z['gain']>0 for z in rows)/len(rows))
 out.append(v);print(v['model'],v['step'],len(rows),round(v['gain'],2),round(v['tcp_error'],2),round(v['toward'],2))
dump('validation.json',out)
