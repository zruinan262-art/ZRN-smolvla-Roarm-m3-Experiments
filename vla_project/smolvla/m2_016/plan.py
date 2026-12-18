from audit import *
events=read('../M2-015/phases.json')
p={s:[] for s in splits}
for e in read('../M2-012/audit/inventory.json')['episodes']:
 for a,z in e['runs']:
  if z-a>=5:p[e['split']].append(dict(episode=e['ep'],layout=e['layout'],task=e['code'],language=e['lang'],start=a,end=z,rows=z-a,windows=z-a-4))
for sp in splits:
 print(sp,len(p[sp]),sum(y['windows'] for y in p[sp]))
 assert sum(y['windows'] for y in p[sp])==sum(v['stats']['5']['count'] for v in events.values() if v['split']==sp)
dump('manifests/run_plan.json',p)
