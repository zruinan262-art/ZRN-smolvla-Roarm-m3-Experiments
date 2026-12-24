from dual import *
# 归档回读只查本轮封存内容。确保选中图像、原始时钟、派生边一一对应。
proof={}
for root in ['synthetic','episodes','checks']:
 for d in Path(root).iterdir():
  if not (d/'outcome.json').exists() or 'diagnostic' in d.name:continue
  task=json.loads((d/'task.json').read_text());stats=json.loads((d/'outcome.json').read_text())
  rows=readlines(d/'sync.jsonl');candidates=readlines(d/'candidates.jsonl')
  assert len(rows)==stats['count'] and sum(r['ok'] for r in rows)==stats['valid']
  for k in task['cameras']:
   seen=set()
   for f in readlines(d/(k+'.jsonl')):
    assert hashlib.sha256((d/f['image']).read_bytes()).hexdigest()==f['sha256']
   for r in rows:
    if not r['ok']:continue
    assert r[k]['seq'] not in seen and abs(r[k]['camera_ns']-r['rx_ns'])<=100*MS
    seen.add(r[k]['seq'])
    if 'wrist' in task['cameras']:assert r['gap_ms']<=50 and r['front']['sha256']!=r['wrist']['sha256']
  for x in candidates:
   j=x['slot'];a,b=rows[j:j+2]
   assert a['ok'] and b['ok'] and b['state']['q']==x['A_rad'] and x['to_slot']==j+1 and all(150<=n<=250 for n in x['dt_ms'])
  proof[str(d)]=[len(rows),stats['valid'],len(candidates)]
print(proof)
Path('integrity.json').write_text(json.dumps(proof))
