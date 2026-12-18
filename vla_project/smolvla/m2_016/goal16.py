# All runs start from a fixed initial scene. Only image, state and text are sent to the model.
import numpy as np,json,time
from pathlib import Path
root=Path('simulation/challenge')
def judge(rows,task):
 i=(int(task)-1)//2;box=np.array([[.384,.092],[.374,-.072]])[(int(task)-1)%2]
 a=[v for row in rows for v in row['steps']]
 q=np.array([rows[0]['q']]+[v['q'] for v in a]);raw=np.array([v['raw'] for v in a])
 xyz=np.array([v['tcp'] for v in a]);balls=np.array([v['pos'] for v in a])
 d=[v['diagnostics'] for v in a];p=balls[:,i];dist=np.linalg.norm(xyz[:,None]-balls,axis=2)*1000
 mask=np.array([v['contact_bits'] for v in d])
 ct=(mask[:,i]&96)>0;two=(mask[:,i]&96)==96
 illegal=((mask[:,i]&31)!=0).any() or np.delete(mask,i,axis=1).any()
 blocks=np.array([v['block'] for v in d]);depth=np.array([v['depth_mm'] for v in d]).max(1)
 env=np.array([v['environment_overlap_mm'] for v in d])
 limits=np.array([3.1416,1.5708,2.95,1.5708,3.1416,1.5]);lower=-limits.copy();lower[2]=-1.;lower[5]=0
 outside=lambda u:((u<lower-1e-6)|(u>limits+1e-6)).any(1)
 bad=(depth>.5)|(env>.5)|outside(q[1:])|(blocks!=0)
 reasons=[]
 if illegal:reasons.append('非目标球或非指部接触')
 if (depth>.5).any():reasons.append('球臂穿透')
 if (env>.5).any():reasons.append('球与环境穿透')
 if outside(q).any():reasons.append('执行越限')
 if outside(raw).any():reasons.append('原始指令越限')
 if (blocks&1).any():reasons.append('桌面拦截')
 if (blocks&2).any():reasons.append('框沿拦截')
 if (blocks&4).any():reasons.append('自碰拦截')
 # Conservative acceptance: simultaneous opposing contact for >=0.4 s, no dropout before the rim.
 above=(np.abs(p[:,:2]-box)<[.032,.041]).all(1)&(p[:,2]>.072)
 inside=(np.abs(p[:,:2]-box)<[.032,.041]).all(1)&(abs(p[:,2]-.026)<.001)
 speed=np.linalg.norm([v['vel'][i] for v in d],axis=1)
 trace=two.flatten();edges=np.diff(np.r_[False,trace,False].astype(int))
 stable=lift=carry=release=settle=None
 for left,right in zip(np.where(edges==1)[0],np.where(edges==-1)[0]):
  if right-left<48:continue
  l=left//24;h=right//24
  if q[max(0,l-5):l+2,5].max()-q[l+1:min(len(q),h+2),5].min()<np.radians(3):continue
  stable=(left+48)/120
  for j in range((left+47)//24,h):
   if p[j,2]<.042 or xyz[j,2]-xyz[l,2]<.015:continue
   lift=(j+1)/5
   for k in range(j,h):
    if not above[k] or np.min(p[j:k+1,2])<.04:continue
    carry=(k+1)/5
    if h+5>=len(p) or q[min(len(p),h+4),5]-q[k+1,5]<np.radians(3):continue
    if not above[h-1] or ct[h+2:].any():continue
    release=(h+1)/5
    if np.all(inside[-5:]) and speed[-5:].max()<.01:settle=len(p)/5
    break
   break
  if settle:break
 success=settle is not None and not reasons
 level=7 if success else 6 if release else 5 if carry else 4 if lift else 3 if stable else 2 if ct.any() else 1 if dist[:,i].min()<50 else 0
 why=['未进入 50 mm','接近但未触指','触指未稳定夹持','夹持未有效抬升','未持球到框上','未松开','未稳定落框或违规','成功'][level]
 valid=~bad
 first=lambda a:float((np.where(a)[0][0]+1)/5) if a.any() else None
 return dict(task=task,success=success,stage=level,reason=why,issues=reasons,steps=len(p),contact=first(ct.any(1)),bilateral_ms=float(1000*two.sum()/120),grasp=stable,lift=lift,above=carry,release=release,settle=settle,nearest=float(dist[:,i].min()),valid_min=float(dist[valid,i].min()) if valid.any() else None,nearest_color=['红','绿','蓝'][dist.min(0).argmin()],max_ball_displacement_mm=float(np.max(np.linalg.norm(p-np.array(rows[0]['pos'][i]),axis=1))*1e3),max_depth_mm=float(depth.max()),env_mm=float(env.max()),blocks=[int(((blocks&j)!=0).sum()) for j in [1,2,4]],raw_limit_count=int(outside(raw).sum()),executed_limit_count=int(outside(q).sum()),max_applied_delta_deg=float(abs(np.degrees(np.diff(q,axis=0))).max()),max_control_difference_deg=float(abs(np.degrees(raw-q[1:])).max()))
def write(p,x):
 f=p.with_suffix('.tmp');f.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False));f.replace(p)
def update():
 allrows=[json.loads(p.read_text()) for p in sorted(root.glob('*/score.json'))];tasks={}
 for t in sorted(set(z['task'] for z in allrows)):
  r=sorted([z for z in allrows if z['task']==t],key=lambda v:v['attempt'])
  good=[x for x in r if x['success']]
  best=good[0] if good else max(r,key=lambda v:(v['stage'],v['bilateral_ms'],-(v['valid_min'] if v['valid_min']!=None else 1e6)))
  tasks[t]=dict(tried=len(r),passed=len(good),best=best)
 data=dict(tasks=tasks,all=allrows);write(root/'progress.json',data)
 return data
