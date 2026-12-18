import json,time
from pathlib import Path
def lines(f):
 return [json.loads(l) for l in Path(f).read_text().splitlines() if l.endswith('}')]
Path('previous.js').write_text('const previous='+json.dumps(lines('../M2-013/metrics.jsonl'))+';')
while True:
 try:
  rows=lines('logs/metrics.jsonl') if Path('logs/metrics.jsonl').exists() else []
  status=json.loads(Path('selection.json').read_text()) if Path('selection.json').exists() else {}
  done=Path('finished.json').exists()
  p=Path('live.tmp');p.write_text('update('+json.dumps(dict(rows=rows,selection=status,done=done))+');');p.replace('live.js')
  if done:break
 except (OSError,ValueError):pass
 time.sleep(3)
