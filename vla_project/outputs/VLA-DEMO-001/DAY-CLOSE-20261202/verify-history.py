"""Verify historical manifests against unchanged originals or exact archived byte snapshots."""
from hashlib import sha256
from pathlib import Path
import sys

root=Path('vla_project/outputs/VLA-DEMO-001')
close=root/'DAY-CLOSE-20261202'
snapshots=[root/'PHASE-02'/'phase01-document-snapshot']
snapshots.extend(root/f'PHASE-02-RECOVERY-{n:03d}'/s for n,s in (
    (1,'phase02-snapshot'),(2,'recovery001-snapshot'),(3,'recovery002-snapshot'),
    (4,'recovery003-snapshot'),(5,'recovery004-snapshot')))
snapshots.append(close/'pre-close-snapshot')
phases=[('PHASE-01',26),('PHASE-02',280),*((f'PHASE-02-RECOVERY-{i:03d}',n)
    for i,n in enumerate((223,357,197,109,52),1))]
total=0
failed=0
for stage,expected in phases:
    lines=(root/stage/'SHA256SUMS').read_text().splitlines()
    valid=0
    for row in lines:
        digest,name=row.split(maxsplit=1)
        for path in [Path(name),*(snapshot/name for snapshot in snapshots)]:
            if path.is_file():
                with path.open('rb') as stream:
                    hasher=sha256()
                    for chunk in iter(lambda: stream.read(1048576), b""):
                        hasher.update(chunk)
                    actual=hasher.hexdigest()
                if actual==digest:
                    print(f'{stage} {name} OK via {path}')
                    valid+=1
                    break
        else:
            print(f'{stage} {name} FAIL')
    print(f'{stage}: actual lines={len(lines)} verified={valid} expected={expected}')
    total+=valid
    failed+=(valid!=expected or len(lines)!=expected)
print(f'Total verified={total} expected={sum(x[1] for x in phases)}')
sys.exit(bool(failed))
