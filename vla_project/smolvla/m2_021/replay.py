"""021.1 原始槽位与仿真时钟分开保留。仅修改建场时的颜色顺序。"""
from sim16 import *
from features import phase_record
from goal16 import judge
from multiprocessing import Pool
base=balls.copy()
episodes=read('../M2-012/audit/inventory.json')['episodes']
def layout(e):
 return base[[[1,0,2][g['layouts'][e['layout']].index(k)] for k in '红绿蓝']]
def run(args):
 e,mode=args;n=e['ep'];task=e['code'];i=(int(task)-1)//2
 balls[:]=base if mode=='fixed' else layout(e)
 src=lines(R/n/'sync.jsonl');qd,ph=phase_record(n)
 valid=np.where(np.isfinite(qd).all(1))[0]
 assert len(valid)==e['paired'] and read(R/n/'outcome.json')['outcome']=='成功'
 for j in valid:
  st=src[j]['state'];wire=st['wire_rad']
  assert np.allclose(np.radians(qd[j]),wire[:5]+[np.pi-wire[5]])
 # 缺槽仅在控制器维持上一指令，不生成示教标签或填入统计
 ids=np.arange(valid[0],valid[-1]+1);ok=np.isin(ids,valid)
 ref=np.radians(qd[valid[np.searchsorted(valid,ids,'right')-1]])
 xyz=np.array([c.tcp(u) for u in ref])
 q=np.clip(ref[0],*lim.T);engine=Bullet(q);steps=[];start=q.copy()
 for y in ref[1:]:
  q,d=engine.move(q,y)
  steps.append(dict(q=q,tcp=c.tcp(q),diagnostics=d,pos=d['pos'],raw=y))
 s=judge([dict(q=start,pos=balls,steps=steps)],task)
 actual=np.vstack([start]+[v['q'] for v in steps]);tcp=np.vstack([c.tcp(start)]+[v['tcp'] for v in steps])
 pos=np.array([balls]+[v['pos'] for v in steps]);err=np.abs(np.degrees(actual-ref))[ok]
 distance=np.linalg.norm(xyz-balls[i],axis=1)*1000
 rx=np.array([src[j]['state']['rx_ns'] if a else np.nan for j,a in zip(ids,ok)])
 phase=np.array(ph)[ids]
 np.savez_compressed(f'{mode}/{n}',ref=ref,xyz=xyz,q=actual,tcp=tcp,pos=pos,phase=phase,slot=ids,ok=ok,rx=rx,bits=[v['diagnostics']['contact_bits'] for v in steps],block=[v['diagnostics']['block'] for v in steps],depth=[v['diagnostics']['depth_mm'] for v in steps])
 s.update(ep=n,mode=mode,layout=e['layout'],miss=int((~ok).sum()),maxdeg=err.max(),mae=err.mean(),axes=err.max(0).tolist(),kin_mm=distance[ok].min(),tcp_mae_mm=np.linalg.norm(tcp-xyz,axis=1)[ok].mean()*1000,rise_mm=(pos[:,i,2].max()-.022)*1000,final=pos[-1,i].tolist(),rx_bad=int((abs(np.diff(rx)*1e-9-.2)>.05).sum()),close_mm=np.min(distance[ok&(phase==2)],initial=1e6) if (ok&(phase==2)).any() else None)
 print(mode,n,s['reason'],round(s['kin_mm'],1),round(s['nearest'],1),s['blocks'],flush=True)
 return s
if __name__=='__main__':
 for m in ['matched','fixed']:Path(m).mkdir(exist_ok=True)
 with Pool(5) as p:
  for m in ['matched','fixed']:
   dump(m+'.json',p.map(run,[(e,m) for e in episodes if m=='matched' or e['layout']!='E']))
