from legacy29 import *
import source28 as src
from functools import lru_cache
from scipy.spatial import ConvexHull
import csv
meta=src.read(src.out/'quality.json')
def save(path,obj):
 Path(path).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,default=lambda x:x.tolist(),indent=1))
def lowpos(m):
 ps=[]
 for k,p in mesh[-2:]:
  z=p@m[k,2,:3];ps.append((m[k,:3,:3]@p[z.argmin()]+m[k,:3,3])*1000)
 return np.array(ps)
@lru_cache(None)
def gap(q):
 return [np.nan if v is None else v for v in width(np.degrees(q))[1:]]
def key(d):
 return d['events'][0]['first'],d['events'][0]['end'],d['events'][1]['first'],d['events'][1]['end']
def raw(d):
 ep=d['ep'];p=src.paths[ep];a=src.rows(ep);t=read(p/'task.json')
 assert t['language']=='Pick up the red ball and put it into the basket.' and t['mode']=='PHONE_TELEOP'
 assert t['coordinates_mm']==None
 samples=[r['state'] for r in a];ok=np.array([bool(v) for v in samples]);assert ok[0]
 # 按有效包偏移核实关节和 xyz，保留图像配对失败但有真实角度的记录。
 conn=p.parent.parent/read(p/'outcome.json')['connection']
 log=read(conn/'session.json')['requests'];bytime={r['rx_ns']:r for r in log if r['valid']}
 wire=(conn/'rx.bin').read_bytes()
 ref=[];fw=[];times=[];indices=[]
 for j,r in enumerate(a):
  s=r['state'];indices.append([r[v]['image'] if r.get(v) else None for v in ('front','wrist')])
  if not s:ref.append(ref[-1]);times.append(-1);fw.append([np.nan]*3);continue
  h=bytime[s['rx_ns']];x=h['rx_offset'];w=json.loads(wire[x:x+h['rx_length']])
  q=[w[v] for v in 'bsetr']+[np.pi-w['g']]
  assert w['T']==1051 and np.allclose(q,s['q'],atol=1e-8,rtol=0)
  ref.append(q);fw.append([w[v] for v in 'xyz']);times.append(s['rx_ns'])
 times=np.array(times);assert np.all(np.diff(times[ok])>0)
 ref=np.array(ref);M=np.array([matrices(q) for q in ref]);feet=np.array([lowpos(m) for m in M])
 tcp=np.array([c.tcp(q) for q in ref])*1000
 mid=np.array([jaw(q)[0] for q in ref])*1000
 widths=np.array([gap(q[5]) for q in ref])
 j,k,l,h=key(d);assert ok[[j,k,l,h]].all()
 np.savez_compressed('fk/'+ep,ref=ref,ok=ok,ns=times,paired=[v['ok'] for v in a],time=np.array([v['timestamp'] for v in a],float),feet=feet,tcp=tcp,mid=mid,fw=fw,width=widths,axis=M[:,5,:3,2],shoulder=M[:,2,:3,3]*1000)
 save('fk/'+ep+'.json',dict(folder=str(p.relative_to(src.runs)),images=indices))
 print(ep,ok.sum(),feet[k,:,2].round(1),mid[k].round(),widths[k].round(),mid[l].round(),flush=True)
def fk(d):return dict(np.load('fk/'+d['ep']+'.npz'))
if __name__=='__main__':
 Path('fk').mkdir(exist_ok=True)
 for link in c.TREE.findall('link'):
  if link.find('visual') is not None:
   for k in ['origin','geometry/mesh']:assert link.find('visual/'+k).attrib==link.find('collision/'+k).attrib
 with Pool(5) as pool:pool.map(raw,meta)
