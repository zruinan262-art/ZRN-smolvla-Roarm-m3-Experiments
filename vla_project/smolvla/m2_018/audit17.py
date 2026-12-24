from features import *
from PIL import Image,ImageDraw
out=Path('../M2-017')
episodes=read('../M2-012/audit/inventory.json')['episodes']
edges=list(csv.DictReader(open('../M2-012/audit/edges.csv',encoding='utf-8-sig')))
timing=[e for e in edges if set(e['reasons'].split('|'))&{'camera','tx','rx'}]
ok={(e['episode'],int(e['slot'])) for e in edges if int(e['valid'])}
a=read('manifests/train.json')
assert all((v['n'],v['slot']+j) in ok for v in a.values() for j in range(5))
stats=dict(n=len(episodes),paired=sum(v['paired'] for v in episodes),labels=sum(v['source_actions'] for v in episodes),time_edges=len(timing),time_train=sum(e['episode'] in g['episodes']['train'] for e in timing),clear_train=0)
sheet=Image.new('RGB',(6*160,8*175),'white');draw=ImageDraw.Draw(sheet);selection=[]
for i,n in enumerate(sorted(g['episodes']['train'])):
 m=read('../M2-012/cache/'+n+'.json');x=np.load('../M2-012/cache/'+n+'.npy',mmap_mode='r')
 for j,stage in enumerate([2,6]):
  v=min((v for v in a.values() if v['n']==n),key=lambda v:(stage not in v['steps'],not v['edge'],abs(v['phase']-stage),v['slot']))
  k=i*2+j;u=k%6*160;w=k//6*175
  sheet.paste(Image.fromarray(x[m[str(v['slot'])][0]]).resize((160,160)),(u,w))
  draw.text((u,w+158),f"{k+1} {n} {v['slot']}",fill='black')
  selection.append(v)
stats['clear_train']=sum(v['edge'] for v in a.values())
print(stats);dump(out/'audit.json',stats);dump(out/'frames.json',selection);sheet.save(out/'frames.jpg',quality=92)
