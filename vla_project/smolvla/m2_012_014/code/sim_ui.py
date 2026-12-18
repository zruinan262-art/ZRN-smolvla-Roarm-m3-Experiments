from gallery import *
s=read(U/'sim-full.json')
seq=[s['rows'][0]['q']]+[q for r in s['rows'] for q in r['pred'][:2]]
assert len(seq)==379 and all(r['q']==seq[2*i] for i,r in enumerate(s['rows']))
for i,r in enumerate(s['rows']):
 assert (U/'visual'/f'sim{i:03}.png').exists() and np.allclose(c.tcp(r['q']),r['tcp'])
row=dict(sim=True,ep=s['episode'],slot=0,layout='E',task='01',lang=g['tasks']['01']['language'],stage='未确认抓取',img='visual/sim000.png',mode='运动学闭环 · 75.6 秒',traces={str(s['step']):[pose(q) for q in seq]})
(U/'extra.js').write_text('dataset.items.push('+json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(',',':'))+');')
