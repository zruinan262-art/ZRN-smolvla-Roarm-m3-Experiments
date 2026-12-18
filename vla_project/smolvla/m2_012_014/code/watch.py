from pathlib import Path
import json,time
root=Path.cwd()
for _ in range(18000):
 try:
    rows=[json.loads(line) for line in Path('metrics.jsonl').read_text().splitlines() if line.endswith('}')]
    done=Path('finished.json').exists()
    data=dict(rows=rows,done=done)
    p=Path('live.tmp');p.write_text('update('+json.dumps(data)+');');p.replace('live.js')
    if done:break
 except (OSError,ValueError):pass
 time.sleep(1)
