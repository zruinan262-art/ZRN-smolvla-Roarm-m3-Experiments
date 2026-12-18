from pathlib import Path
import hashlib,json,numpy as np,cv2,time,concurrent.futures as cf
from layout_roi import observation_profile
cv2.setNumThreads(1)
profile,convert=observation_profile()
Path('audit/roi.json').write_text(json.dumps(profile,ensure_ascii=False))
R=Path('../M2-011/HUMAN_ASSISTED');g=json.loads((R/'progress.json').read_bytes())
def process(v):
 i,path,sha=v; raw=path.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==sha,path
 img=convert(raw)
 core=img[32:224,4:252]
 y=cv2.cvtColor(core,cv2.COLOR_RGB2GRAY)
 return i,img,[float(x) for x in (cv2.Laplacian(y,cv2.CV_32F).var(),y.mean(),(y<5).mean(),(y>250).mean())],hashlib.sha256(img.tobytes()).hexdigest()
t=time.time()
with cf.ThreadPoolExecutor(max_workers=7) as pool:
 for split in ['train','validation','test']:
  for name in g['episodes'][split]:
   d=R/name;out=Path('cache')/name
   if out.with_suffix('.json').exists():continue
   hashes={k:h for h,k in (l.split(maxsplit=1) for l in (d/'SHA256SUMS').read_text().splitlines())}
   rows=[(r['slot'],d/r['camera']['image'],hashes[r['camera']['image']]) for r in map(json.loads,open(d/'sync.jsonl')) if r['paired_index']!=None]
   a=[];meta={}
   for i,img,m,h in pool.map(process,rows):
    meta[i]=[len(a),*m,h];a.append(img)
   np.save(out,np.stack(a));out.with_suffix('.json').write_text(json.dumps(meta))
   print(name,len(a),round(time.time()-t,1))
