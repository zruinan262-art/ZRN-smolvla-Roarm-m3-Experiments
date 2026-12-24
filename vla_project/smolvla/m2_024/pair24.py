"""相机专用第二轮。每个 200 ms 槽先取最靠近中心的腕图，再取同槽内最近的全局图。"""
from pathlib import Path
import os,time,json,threading,urllib.request,collections,hashlib,statistics
import numpy as np
os.chdir(Path(__file__).resolve().parents[1])
url=json.loads(Path('session.json').read_text())['url']
out=Path('paired');out.mkdir()
keys=['front','wrist'];streams={k:collections.deque(maxlen=40) for k in keys};logs={k:[] for k in keys};done=threading.Event()
def read(k):
 seq=0;sha=None
 while not done.is_set():
  try:
   with urllib.request.urlopen(url+k,timeout=1) as res:
    m=json.loads(res.headers['X-Frame'])
    b=res.read()
   if m['seq']!=seq:
    digest=hashlib.sha256(b).hexdigest();seq=m['seq']
    m.update(ns=int(m['ns']),sha256=digest,repeat=sha==digest);sha=digest
    streams[k].append((m,b));logs[k].append(m)
  except OSError as e:print(e)
  done.wait(.011 if k=='front' else .024)
workers=[threading.Thread(target=read,args=(k,)) for k in keys]
for x in workers:x.start()
try:
 time.sleep(.6);start=max(streams[k][-1][0]['ns'] for k in keys)+200000000
 slots=[]
 for i in range(150):
  t=start+i*200000000
  limit=time.monotonic()+.5
  while min(streams[k][-1][0]['ns'] for k in keys)<t+100000000 and time.monotonic()<limit:time.sleep(.004)
  item=dict(slot=i,center_ns=t);ref=t
  for k in ['wrist','front']:
   choices=[z for z in streams[k].copy() if t-100000000<=z[0]['ns']<t+100000000 and not z[0]['repeat']]
   if not choices:continue
   r,b=min(choices,key=lambda z:abs(z[0]['ns']-ref));ref=r['ns']
   p=out/f'{k}-{i:03}.jpg';p.write_bytes(b);item[k]=dict(r,path=p.as_posix())
  gap=abs(item['front']['ns']-item['wrist']['ns'])/1e6 if all(k in item for k in keys) else None
  item.update(ok=gap!=None and gap<=50,gap_ms=gap);slots.append(item)
finally:
 done.set()
 for w in workers:w.join()
gaps=[r['gap_ms'] for r in slots if r['gap_ms']!=None]
stats=dict(valid=sum(r['ok'] for r in slots),images=sum(k in r for k in keys for r in slots),mean=statistics.mean(gaps),p95=float(np.percentile(gaps,95)),max=max(gaps))
for k in keys:
 a=[r for r in logs[k] if start-100000000<=r['ns']<start+29900000000]
 n=a[-1]['seq']-a[0]['seq']+1
 stats[k]=dict(fps=(n-1)*1e9/(a[-1]['ns']-a[0]['ns']),observed=len(a),skipped=n-len(a),repeat=sum(x['repeat'] for x in a),longest_ms=float(max(np.diff([x['ns'] for x in a]))/1e6))
 (out/(k+'.json')).write_text(json.dumps(a))
(out/'slots.json').write_text(json.dumps(slots))
(out/'result.json').write_text(json.dumps(stats,indent=2))
