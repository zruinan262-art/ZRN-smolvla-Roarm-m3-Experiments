from geometry16 import *

from PIL import Image
import shutil
D=Path('reports');P=Path('predictions')
def p(q,j,pos=balls):
 a=pose(q);a['pos']=np.array(pos).tolist()
 for v in pos-balls:
  m=np.eye(4);m[:3,3]=v;a['m'].append(m.T.flatten().tolist())
 a['dist']=round(float(np.linalg.norm(c.tcp(q)-pos[j//2])*1000),2)
 return a
def build():
 selection=read('selection.json');best=selection['best'];end=read('finished.json')
 obj=dict(best=best,selection=selection,end=end,langs=[g['tasks']['%02d'%k]['language'] for k in range(1,7)],sample=read(D/'actual_sampling.json'),scores=read(D/'evaluation.json'),lang=read(D/'language.json'),stats={},tracks={},windows={},dpanel={})
 for k in ['first','reference01']+['bullet%02d'%j for j in range(1,7)]:
  obj['stats'][k]=read(S/(k+'-stats.json'));v=np.load(S/(k+'.npz'));j=int(k[-1])-1 if k.startswith('bullet') else 0
  obj['tracks'][k]=[p(q,j,r) for q,r in zip(v['q'],v['pos'])]
 a=dict(np.load(P/'common.npz'));src=lines('datasets/test/source.jsonl')
 def photo(ep,slot):
  m=read('../M2-012/cache/'+ep+'.json');x=np.load('../M2-012/cache/'+ep+'.npy',mmap_mode='r')[m[str(slot)][0]]
  file=D/f'{ep}-{slot}.png';Image.fromarray(x).save(file);return str(file)
 for j in range(6):
  task='%02d'%(j+1);where=np.where(a['task']==task)[0];obj['windows'][task]=[]
  for i in where:
   v=src[a['ids'][i]];ep=v['episode'];slot=v['slot']
   obj['windows'][task].append(dict(ep=ep,slot=slot,image=photo(ep,slot),models={k:[p(x,j) for x in [a['q'][i],*a[k][i]]] for k in ['target','first','best','final','base','hold','velocity']}))
 dsrc=lines('datasets/validation/source.jsonl')
 for sel in selection['history']:
  s=sel['step'];data=np.load(P/f'D-{s}.npz')
  for row,i in enumerate(data['ids']):
   v=dsrc[i];task=v['task'];j=int(task)-1
   if row%3!=2:continue
   w=obj['dpanel'].setdefault(task,dict(ep=v['episode'],slot=v['slot'],image=photo(v['episode'],v['slot']),models={}))
   for k,h in [('target','target'),(str(s),'pred')]:w['models'][k]=[p(x,j) for x in [data['states'][row],*data[h][row]]]
 Path('data16.js').write_text('const lab='+json.dumps(obj,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';')
 for f in ['index.html','ui16.js']:shutil.copy(Path(__file__).parent/f,f)
if __name__=='__main__':build()
