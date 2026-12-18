import json,hashlib,math,collections,csv,itertools
import numpy as np
from pathlib import Path
from collections import Counter
R=Path('../M2-011/HUMAN_ASSISTED')
def read(p):return json.loads(Path(p).read_bytes())
def lines(p):return [json.loads(l) for l in open(p)]
def dump(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,indent=1))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def runs(ids):
 return [[v[0],v[-1]+1] for _,t in itertools.groupby(enumerate(sorted(ids)),lambda a:a[1]-a[0]) if (v:=[k for i,k in t])]
def starts(ids):return [k for a,b in runs(ids) for k in range(a,b-9)]
g=read(R/'progress.json')
lim=np.array([a['urdf_limits_rad'] for a in read('../M2-007/analysis.json')['axes']])
splits=['train','validation','test']
if __name__=='__main__':
 episodes=[];unique=set();raws=set();times=[];reason=Counter();first=Counter();urdf=Counter();fw=Counter();edges=[];plan={k:[] for k in splits};meta={};all_i=[];taskcount=Counter();raw_state=[];accepted=[];counts=Counter()
 for split in splits:
  for name in g['episodes'][split]:
   d=R/name
   load=lambda k:read(d/(k+'.json'))
   task=load('task');q=load('quality');s=load('session');o=load('outcome');seg=load('segments')
   k=task['code'];layout=task['layout'];lang=f"Put the {['red','green','blue'][(int(k)-1)//2]} ball into the {['left','right'][(int(k)-1)%2]} basket."
   assert o['outcome']=='成功' and o['summary_sha256']==sha(d/'summary.json') and name not in unique
   assert task['take']==o['take']==name and k==o['code'] and layout==o['layout'] and split==task['split']==o['split']==dict(A='train',B='train',C='train',D='validation',E='test')[layout]
   assert lang==task['language']==o['language']==g['tasks'][k]['language'] and task['order']==g['layouts'][layout] and task['roi_xywh']==[144,4,1328,1055]
   assert s['closed'] and s['reason'] in ('USER_STOP','PAGE_LOST') and not s['serial_errors'] and not s['motion_commands'] and not s['torque_commands']
   assert s['raw_sha256']==sha(d/'rx.bin') and s['raw_sha256'] not in raws
   raws.add(s['raw_sha256']);unique.add(name);taskcount[k]+=1;times.append([s['opened_utc_ns'],s['closed_utc_ns'],name])
   rows=lines(d/'sync.jsonl');src=lines(d/'candidates.jsonl');good={x['slot']:x for x in src};I=set();L,H=seg['interval'];obs={};arm={};over=Counter();cross=Counter();first_ep=Counter()
   assert len(rows)==q['planned'] and len(good)==len(src)==q['actions']
   for j,x in enumerate(rows):
    assert j==x['slot']
    if x['paired_index'] is None:continue
    assert x['episode']==name and x['task_id']==k and x['layout']==layout and x['split']==split and x['mode']=='HUMAN_ASSISTED' and x['action'] is None and abs(x['host_gap_ms'])<=100
    st=x['state'];a=np.array(st['q']);wire=np.array(st['wire_rad']);assert np.allclose(a[:5],wire[:5]) and abs(a[5]-(math.pi-wire[5]))<1e-6 and np.isfinite(a).all()
    u=np.where((a<lim[:,0]-1e-8)|(a>lim[:,1]+1e-8))[0]+1
    pos=np.rint([2048,2048,1024,2048,2048,0]+wire*np.array([-1,1,1,1,-1,1])*4096/math.tau)
    ff=np.where((pos<[0,1024,1024,1024,0,700])|(pos>[4096,3072,3071,3072,4096,3396]))[0]+1
    arm[j]=(set(u.tolist()),set(ff.tolist()));obs[j]=a;raw_state.append(a)
    all_i.append([x['image_sha256'],name,j,split])
   assert len(obs)==q['paired']
   for j in range(len(rows)-1):
    why=[];us=set();fs=set();dt=[];jump=None
    if j not in obs or j+1 not in obs:why=['missing']
    else:
     x,y=rows[j:j+2];dt=[(y[t]-x[t])/1e6 for t in ['tx_ns','rx_ns']]+[(y['camera']['camera_ns']-x['camera']['camera_ns'])/1e6]
     why=[t for t,v in zip(['tx','rx','camera'],dt) if not 150<=v<=250]
     if why:cross['time']+=1
     us=arm[j][0]|arm[j+1][0];fs=arm[j][1]|arm[j+1][1]
     if us:why.append('urdf');urdf.update(us)
     if fs:why.append('firmware');fw.update(fs)
     jump=float(max(abs(obs[j+1]-obs[j])))
     if jump>.20:why.append('jump')
     if not L<=j<H:why.append('trim')
    if j in good:
     z=good[j]; assert z['kind']=='DERIVED_ACTION' and z['mode']=='HUMAN_ASSISTED' and not z['commanded'] and z['episode']==name and z['to_slot']==j+1 and z['task_id']==k and z['layout']==layout and z['split']==split and np.array_equal(z['q_rad'],obs[j]) and np.array_equal(z['A_rad'],obs[j+1])
     if not why:I.add(j);accepted.append(obs[j+1])
    elif not why:raise AssertionError((name,j))
    if why:
     reason.update(why);over.update(why);key='time' if why[0] in ('rx','tx','camera') else why[0];first[key]+=1;first_ep[key]+=1
    edges.append([name,j,j+1,int(j in good),int(j in I),'|'.join(why),','.join(map(str,sorted(us))),','.join(map(str,sorted(fs))),jump,*dt,*['']*(3-len(dt))])
   assert starts(good)==seg['window10_starts'] and len(starts(good))==q['windows10']
   for t in ['camera','tx','rx','jump','urdf','missing']:assert over[t]==q['excluded'].get(t,0),(name,t)
   reason.update(cross);ids=starts(I)
   # Keep complete windows only, store each eligible source row once.
   for a,b in runs(I):
    if b-a>=10:
     plan[split].append(dict(episode=name,layout=layout,task=k,language=lang,start=a,end=b,rows=b-a,windows=b-a-9))
   episodes.append(dict(ep=name,layout=layout,code=k,split=split,lang=lang,paired=len(obs),planned=len(rows),hz=q['hz'],source_actions=len(src),source_windows=q['windows10'],actions=len(I),windows=len(ids),missing=q['missing'],gaps=q['max_gap_ms'],rejected=over,exclusive=first_ep,starts=ids,runs=runs(I),reason=q['reason']))
   counts.update(dict(planned=len(rows),paired=len(obs),potential=len(rows)-1,source_actions=len(src),source_windows=q['windows10'],valid=len(I),windows=len(ids),fragments=len(runs(I)),short=sum(b-a for a,b in runs(I) if b-a<10)))
 times.sort();assert all(a[1]<b[0] for a,b in zip(times,times[1:]))
 images=collections.defaultdict(list)
 for h,*m in all_i:images[h].append(m)
 duplicates=[v for v in images.values() if len(v)>1]
 assert len(episodes)==36 and len(set((a['layout'],a['code']) for a in episodes))==30 and sum(first.values())+counts['valid']==counts['potential']
 for key,arr in [('state',raw_state),('action',accepted)]:
  data=np.rad2deg(arr);meta[key]=np.percentile(data,[0,5,50,95,100],axis=0).tolist()
 print(counts,reason,first,urdf,fw,taskcount,'duplicate image hashes',len(duplicates))
 print([(k,len(v),sum(s['rows'] for s in v),sum(s['windows'] for s in v)) for k,v in plan.items()])
 print('limit differences',[(a['ep'],a['source_actions']-a['actions']) for a in episodes if a['source_actions']!=a['actions']])
 dump('audit/inventory.json',dict(episodes=episodes,counts=counts,overlap=reason,exclusive=first,urdf=urdf,firmware=fw,tasks=taskcount,duplicates=duplicates,times=times,axis=meta))
 dump('audit/run_plan.json',plan)
 with open('audit/edges.csv','w',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow('episode slot to_slot original valid reasons urdf_axes firmware_axes max_step_rad tx_ms rx_ms camera_ms'.split());w.writerows(edges)
