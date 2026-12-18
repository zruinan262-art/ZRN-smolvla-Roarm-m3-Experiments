from data15 import *
from PIL import Image,ImageDraw
names=['接近','闭合','保持','抬升','搬运','释放','撤离']
modes=['10','8','5','尾10','段10']
def segment(n,q,x):
 j=q[:,5];a=old[n];_,c,l,m,h,_=a['slots'];p=a['p'];end=a['end']
 # Last low-altitude cluster of J6 closing before lift
 ix=[i for i in range(max(1,p-45),p) if x[i,2]<-75 and j[i-1]>54 and j[i-1]-j[i]>2]
 k=ix[-1] if ix else c
 hits=[i for i in ix if i>=k-5]
 if hits:k=max(hits,key=lambda i:j[i-1]-j[i])
 hold=np.nanmedian(j[max(0,h-10):h-4])
 amp=float(np.nanmax(j[h-3:end+1])-hold)
 first=max(1,k-2);second=min(p,k+3)
 up=p+1;far=next((i for i in range(up+1,h) if x[i,2]>-55 or x[i,0]>=307),min(h-1,up+4))
 rel=max(far+1,h-2);back=max(end+1,h+3)
 assert 0<first<second<up<far<rel<back<len(j),(n,first,second,up,far,rel,back)
 bounds=[1,first,second,up,far,rel,back,len(j)]
 phase=np.searchsorted(bounds[1:],np.arange(1,len(j)),side='right')
 return phase.tolist(),bounds,k,h,amp
def blocks(mode,good,N):
 H=int(mode[-2:]) if mode not in ['5','8'] else int(mode)
 for a,z in runs(good):
  for i in range(a,z):
   if i+H<=z or mode=='段10' or mode=='尾10' and z==N:yield i,min(i+H,z)
def flags(r):
 return set(r['reasons'].split('|'))-{''}
def reason(s):
 return next((lab for k,lab in [('missing','缺对'),('camera','间隔'),('tx','间隔'),('rx','间隔'),('urdf','越限'),('firmware','限幅'),('jump','跳变'),('trim','裁边')] if k in s),'有效')
def summarize(f,ids,ph,phaseN=7):
 return np.bincount(np.array(ph)[list(ids)],minlength=phaseN).tolist() if ids else [0]*phaseN
out={};samples=[]
for ix,e in enumerate(eps):
 n=e['ep'];q,x=src(n);ph,bounds,k,h,amp=segment(n,q,x)
 rows=edges[n];N=len(rows);good=set(i for i,v in enumerate(rows) if int(v['valid']))
 assert len(good)==e['actions']
 delta=np.diff(q,axis=0);hasClose=bool(np.nanmax(-delta[bounds[1]-1:bounds[2]-1,5])>=3)
 quality=bool(amp>=5)
 events=[k-1,h-1];info=[]
 for i in events:
  length=next((z-a for a,z in runs(good) if a<=i<z),0)
  adjacent=rows[max(i-9,0):i+10]
  info.append(dict(t=i+1,edge=reason(flags(rows[i])),flags=sorted(flags(rows[i])),span=length,delta=None if np.isnan(delta[i,5]) else float(delta[i,5]),near=Counter(f for w in adjacent for f in flags(w)),tail=N-i))
 summary={}
 for mode in modes:
  wins=list(blocks(mode,good,N));valid=set(i for a,z in wins for i in range(a,z))
  full=[sum(a<=i<z for a,z in wins) for i in events]
  if mode=='10':assert [a for a,z in wins]==e['starts']
  summary[mode]=dict(count=len(wins),unique=len(valid),event=full,starts=summarize(None,[a for a,z in wins],ph),covered=summarize(None,valid,ph),inside=[sum(ph[a]==ph[z-1]==j for a,z in wins) for j in range(7)],touch=[sum(ph[a]<=j<=ph[z-1] for a,z in wins) for j in range(7)],close=sum(ph[i]==1 and delta[i,5]<=-3 for i in valid).__int__(),opening=sum(ph[i]==5 and delta[i,5]>=3 for i in valid).__int__(),pad=sum(10-(z-a) for a,z in wins) if mode.endswith('10') else 0)
 raw=[dict(Counter(reason(flags(rows[i])) for i in range(N) if ph[i]==t)) for t in range(7)]
 out[n]=dict(split=e['split'],layout=e['layout'],code=e['code'],bounds=bounds,phase=ph,old=old[n]['windows'][4],open_amp=amp,clear=[hasClose,quality],info=info,stats=summary,exclusions=raw)
 samples.extend([[n,e['split'],e['code'],mode,names[j],bounds[j],bounds[j+1]-1,*[v[key][j] for key in ['starts','inside','touch','covered']],json.dumps(raw[j],ensure_ascii=False)] for mode,v in summary.items() for j in range(7)])
 if ix%12==0:sheet=Image.new('RGB',(7*138,12*84),'#122636')
 rgb=np.load('cache/'+n+'.npy',mmap_mode='r');meta=read('cache/'+n+'.json')
 for col,t in enumerate([k-3,k,k+3,h-3,h,h+3,h+8]):
  if str(t) in meta:
   im=Image.fromarray(rgb[meta[str(t)][0]]).crop((81,83,219,165))
   ImageDraw.Draw(im).text((0,0),n[-2:]+' #'+str(t),fill='white',stroke_width=1,stroke_fill='black')
   sheet.paste(im,(138*col,84*(ix%12)))
 if ix%12==11:sheet.save(B/f'phase{ix//12}.jpg',quality=93)
dump(B/'phases.json',out)
with open(B/'phases.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow('Episode 划分 任务 方案 阶段 首目标 末目标 起点窗 段内窗 触及窗 唯一监督 排除归因含有效'.split());w.writerows(samples)
for s in splits:
 group=[v for v in out.values() if v['split']==s]
 print(s,Counter((v['info'][1]['edge'],v['clear'][1]) for v in group))
 for mode in modes:
  a=[v['stats'][mode] for v in group]
  print(mode,*(sum(v[k] for v in a) for k in ['count','unique','close','opening','pad']),[[sum(v['event'][j]>0 and y['clear'][j] for v,y in zip(a,group)),sum(v['event'][j] for v,y in zip(a,group) if y['clear'][j])] for j in range(2)])
