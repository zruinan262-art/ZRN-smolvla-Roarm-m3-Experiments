"""Extract the exact requested lift endpoint, duration and hold from a loaded trial."""
import json
from pathlib import Path
import sys
trial,out=map(Path,sys.argv[1:])
goals={}
for line in (trial/'physical.jsonl').open():
    row=json.loads(line)
    if row.get('event')=='goal' and row.get('phase') in ('approach','close','lift'):
        goals[row['phase']]=row
assert set(goals)=={'approach','close','lift'}
assert goals['lift']['controller']==0 and goals['close']['controller']==1
(out/'replay.json').write_text(json.dumps({'source':str(trial),'goals':goals},indent=2)+'\n')
