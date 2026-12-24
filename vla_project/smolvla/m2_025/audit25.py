"""逐个已标记的真实 Episode 复核，不写原片。"""
from pathlib import Path
import sys,itertools,json,hashlib,math,os
import cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
root=Path('/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-025')
phone=os.environ.get('M2_MODE')=='PHONE_TELEOP'
runs=root.parent
if phone:root=root/'phone-demo'
os.chdir(root)
cv2.setNumThreads(1)
def read(f):return json.loads(Path(f).read_bytes())
def lines(f):return [json.loads(s) for s in Path(f).read_bytes().splitlines()]
def save(f,v):Path(f).write_text(json.dumps(v,ensure_ascii=False,indent=1,allow_nan=False))
limits=np.array([x['urdf_limits_rad'] for x in read(runs/'M2-007/analysis.json')['axes']])
model=read(runs.parent/'static/mvp-final-001-20261218T033807Z/one-connection/data/model.json')
def fk(q):
 m={'world':np.eye(4)};it=iter(q)
 for parent,child,mat,move in model['chain']:
  a=m[parent]@mat
  if move:
   v=next(it);x,y=math.cos(v),math.sin(v);a[:,:2]=a[:,:2]@[[x,-y],[y,x]]
  m[child]=a
 return [(m[k][:3,3]*1000).round(2).tolist() for k in model['nodes'][:6]+['hand_tcp']]
def gaps(items):return max([len(list(g)) for key,g in itertools.groupby(items) if not key]+[0])
def vision(arg):
 p,m,size,measure=arg
 b=(p/m['image']).read_bytes()
 if hashlib.sha256(b).hexdigest()!=m['sha256']:return None
 im=cv2.imdecode(np.frombuffer(b,np.uint8),1)
 if im is None or list(im.shape[1::-1])!=size:return None
 if not measure:return True
 small=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA);gray=cv2.cvtColor(small,cv2.COLOR_BGR2GRAY)
 h,s,v=cv2.split(cv2.cvtColor(small,cv2.COLOR_BGR2HSV))
 mask=(((h<10)|(h>170))&(s>100)&(v>70)).astype('uint8')
 _,_,comp,centers=cv2.connectedComponentsWithStats(mask)
 j=1+np.argmax(comp[1:,4]) if len(comp)>1 else None
 area=int(comp[j,4]) if j else 0
 return dict(red=area,xy=centers[j].round(1).tolist() if area>100 else None,sharp=round(cv2.Laplacian(gray,cv2.CV_32F).var().item(),2),white=round(float((gray>=250).mean()*100),3))
def audit(p):
 ep=p.name;task=read(p/'task.json');s=read(p/'outcome.json');a=lines(p/'sync.jsonl');n=len(a)
 assert s['outcome']=='成功' and task['source']=='REAL_DUAL_CAMERA_DEMONSTRATION' and not s['reason']
 assert task['mode']==('PHONE_TELEOP' if phone else 'HUMAN_ASSISTED')
 stats=dict(mode=task['mode'],ep=ep,layout=task['layout'],note=task['operator_layout'],slots=n,views={},label=s['outcome'],valid=sum(x['ok'] for x in a))
 raw=(p/'rx.bin').read_bytes();selected={};views={}
 for k in ['front','wrist']:
  imgs=lines(p/(k+'.jsonl'));used=[x[k]['seq'] for x in a if x[k]]
  assert len(used)==len(set(used))
  selected[k]=set(used)
  with ThreadPoolExecutor(4) as pool:
   results=list(pool.map(vision,[(p,m,task['cameras'][k]['size'],m['seq'] in selected[k]) for m in imgs]))
  views[k]={m['seq']:r for m,r in zip(imgs,results) if isinstance(r,dict)}
  metrics=list(views[k].values())
  stats['views'][k]=dict(raw=len(imgs),decode_fail=results.count(None),selected=len(used),missing=n-len(used),gap=gaps(x[k] is not None for x in a),repeat=sum(m['repeat'] for m in imgs),sharp=float(np.median([r['sharp'] for r in metrics])) if metrics else None,white=float(np.mean([r['white'] for r in metrics])) if metrics else None)
 q=[];trace=[];rx=[];red=[]
 for i,x in enumerate(a):
  assert x['slot']==i
  z=x['state'];v=dict(ok=x['ok'],why=x['reasons'],t=x['timestamp'],gap=x['gap_ms'],q=None)
  for k in views:
   m=x[k];v[k]=ep+'/'+m['image'] if m else None
   v[k+'_quality']=views[k].get(m['seq']) if m else None
  red.append(bool(v['wrist_quality'] and v['wrist_quality']['red']>=350))
  if z:
   assert z['torque']==[int(phone)]*6 and abs(z['q'][5]+z['wire_rad'][5]-math.pi)<1e-7
   rx.append(z['rx_ns']);v.update(q=z['q'],skeleton_mm=fk(z['q']),volts=z['volts'],loads=z['loads'],torque=z['torque'])
  if x['ok']:
   stamps=[z['rx_ns'],x['front']['camera_ns'],x['wrist']['camera_ns']]
   assert max(stamps)-min(stamps)<=50000000
  q.append(z['q'] if z else [np.nan]*6);trace.append(v)
 stats['red_candidate_s']=next((a[i]['timestamp'] for i in range(n-2) if all(red[i:i+3]) and a[i]['state']),None)
 q=np.array(q);d=np.diff(q,axis=0);delta=np.degrees(d[:,5])
 stats['hz']=(len(rx)-1)*1e9/(rx[-1]-rx[0]) if len(rx)>1 else None
 stats['max_rx_ms']=max(np.diff(rx),default=0)/1e6
 stats['missing_run']=gaps(r['ok'] for r in a)
 stats['max_pair_ms']=float(max(np.diff([r['rx_ns'] for r in a if r['ok']]),default=0)/1e6)
 stats['coverage']={str(ms):sum(r['gap_ms'] is not None and r['gap_ms']<=ms for r in a) for ms in (25,50,100)}
 stats['axis_out']=((q<limits[:,0])|(q>limits[:,1])).sum(0).tolist()
 stats['jump_edges']=int((np.abs(d)>.2).any(1).sum());stats['feedback']=len(rx);stats['raw_bytes']=len(raw)
 labels=lines(p/'candidates.jsonl');valid=set()
 for edge in labels:
  assert edge['mode']==task['mode']
  j=edge['slot'];assert a[j]['ok'] and a[j+1]['ok'] and edge['A_rad']==a[j+1]['state']['q'] and edge['q_rad']==a[j]['state']['q'] and len(edge['dt_ms'])==4 and all(150<=x<=250 for x in edge['dt_ms'])
  valid.add(j)
 windows={size:[j for j in sorted(valid) if all(k in valid for k in range(j,j+size))] for size in (5,10)}
 stats.update(actions=len(valid),w5=len(windows[5]),w10=len(windows[10]),events=[])
 # 仅报告可观测的 J6 候选，不把开合等同抓取成功。
 for sign,title in [(-1,'闭合'),(1,'张开')]:
  ids=np.flatnonzero(sign*delta>1)
  for group in np.split(ids,np.flatnonzero(np.diff(ids)>3)+1):
   if not len(group):continue
   i,j=int(group[0]),int(group[-1]+1)
   if not np.isfinite(q[i:j+1]).all() or sign*(q[j,5]-q[i,5])<math.radians(3):continue
   stats['events'].append(dict(event=title,first=i,end=j,t=a[i]['timestamp'],deg=round(float(np.degrees(q[j,5]-q[i,5])),2),complete=all(x['ok'] for x in a[i:j+1]),**{'w'+str(size):sum(l<j and l+size>i for l in starts) for size,starts in windows.items()}))
 stats['events'].sort(key=lambda x:x['first'])
 for ev in stats['events']:
  trace[ev['first']]['event']=ev['event']
 save(root/(ep+'-quality.json'),stats);save(root/(ep+'-trace.json'),trace)
 print(json.dumps(stats,ensure_ascii=False),flush=True)
if __name__=='__main__':
 for p in sorted(Path('episodes').glob('EP-*')):
  if (p/'outcome.json').exists() and read(p/'outcome.json')['outcome']=='成功' and not Path(p.name+'-trace.json').exists():audit(p)
