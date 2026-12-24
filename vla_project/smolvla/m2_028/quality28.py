from source28 import *
def why(a,b):
 reasons=[]
 for r in (a,b):
  if not r['ok']:reasons.append(f"{r['slot']} 槽无效，{r['reasons']}，时差 {r['gap_ms']} ms")
 if not reasons:
  for name,x,y in zip(['查询','反馈','全局','腕部'],stamp(a),stamp(b)):
   dt=(y-x)/1e6
   if not 150<=dt<=250:reasons.append(f'{name} {dt:.2f} ms')
  for i,(x,y) in enumerate(zip(a['state']['q'],b['state']['q']),1):
   if abs(y-x)>.2:reasons.append(f'J{i} 跳变 {abs(y-x):.4f} rad')
 return reasons
def count(seq,n):return sum(max(0,len(s)-n+1) for s in seq)
data=[]
for part,seq in plan().items():
 for num in splits[part]:
  ep=f'EP-{num:06d}';p=paths[ep];a=rows(ep)
  segs=[s for s in seq if s[0]['episode']==ep]
  starts={r['slot'] for s in segs for r in s}
  q=read(p.parent.parent/(ep+'-quality.json'))
  result=[]
  for name,e in zip(['抓取','释放'],q['events'][-3:-1]):
   assert e['event']==('闭合' if name=='抓取' else '张开')
   i,j=e['first'],e['end']
   hits=[s for s in segs if s[0]['slot']<j and s[-1]['to']>i]
   def overlap(n):return sum(i<r['slot']+n and r['slot']<j for s in hits for r in s[:max(0,len(s)-n+1)])
   breaks={k:why(a[k],a[k+1]) for k in range(i-9,j+9) if k not in starts}
   assert all(breaks.values()),(ep,breaks)
   preview=[str((p/a[i][k]['image']).relative_to(runs)) for k in ['front','wrist']]
   assert all((runs/x).is_file() for x in preview)
   result.append(dict(name=name,first=i,end=j,t=e['t'],w5=overlap(5),w10=overlap(10),complete=all(k in starts for k in range(i,j)),longest=max(map(len,hits),default=0),breaks=breaks,preview=preview))
  data.append(dict(ep=ep,split=part,layout=segs[0][0]['layout'],actions=len(starts),gain=sum(r['recovered'] for s in segs for r in s),w5=count(segs,5),w10=count(segs,10),events=result))
  print(num,len(starts),[(v['w5'],v['w10'],v['complete'],v['longest']) for v in result])
  for v in result:
   if not v['w10'] or not v['complete']:print(v['breaks'])
save(out/'quality.json',data)
print([sum(d[k] for d in data) for k in ['actions','gain','w5','w10']])
