from audit import *
from html.parser import HTMLParser
from urllib.parse import unquote
T=Path('../M2-013');U=Path('../M2-014')
class Verify(HTMLParser):
 def handle_starttag(self,tag,attrs):
  for k,v in attrs:
   if k in ['href','src'] and v and not v.startswith('#'):assert (self.parent/unquote(v)).is_file(),v
for f in [Path('index.html'),T/'loss.html',U/'index.html',U/'report.html']:
 parser=Verify();parser.parent=f.parent;parser.feed(f.read_text())
ids=read('lerobot_v3/test/window_starts.json');a=read(U/'E.json');d=read(U/'D.json')
assert a['ids']==ids and len(ids)==352
assert read(U/'selection.json')['best']==int(min([k for k in d['metrics'] if k.isdigit() and int(k)>0],key=lambda k:d['metrics'][k]['all']['mae']))
keys=set()
for sp,steps in [('D',[0,100,300,500,750,1000]),('E18',[0,100,300,500,750,1000]),('E',[0,1000])]:
 ref=read(U/(sp+'.json'))['ids']
 for n in steps:
  x=np.load(U/f'{sp}-{n}.npz');keys.add(x['noise_hash'].item())
  assert np.array_equal(x['ids'],ref) and x['pred'].shape==(len(ref),10,6) and np.isfinite(x['pred']).all()
assert len(keys)==1
for n in [0,1000]:
 full=np.load(U/f'E-{n}.npz');sm=np.load(U/f'E18-{n}.npz')
 assert np.array_equal(full['pred'][[ids.index(i) for i in sm['ids']]],sm['pred'])
 m=np.load(U/f'movie-{n}.npz');first=np.load(U/f'initial-{n}.npz')
 assert np.array_equal(m['pred'][0],first['pred'][0])
r=read(U/'sim-full.json')['rows']
assert len(r)==189 and all(b['q']==a['pred'][1] for a,b in zip(r,r[1:]))
assert len(read(U/'geometry.json'))==379
print('verified',len(ids),len(r),len(keys))
