from pathlib import Path
from hashlib import sha256

r = Path.cwd()
o = r / 'vla_project/outputs/VLA-DEMO-001'
f=o/'OFFICIAL-FIRST-001'; g=f/'OFFICIAL-007-CLOSE'; b=o/'OFFICIAL-008'
d=o/'OFFICIAL-008-CLOSE'; e=o/'OFFICIAL-009-AB-PLAN'; a=o/'OFFICIAL-009-A'
p=o/'OFFICIAL-009.7-PREP'; c=o/'OFFICIAL-009.7-RECOVERY-001'; u=o/'OFFICIAL-009-UI-001'
for folder,anchor,snap,count in [(f,f,g/'original',61),(g,r,b/'prior-close-original',22),
 (b,r,d/'original',98),(d,r,e/'original',37),(e,r,a/'prior-plan-original',27),
 (a,r,p/'original',319),(p,r,c/'original',37),(c,r,u/'original',41)]:
    rows=(folder/'SHA256SUMS').read_text().splitlines()
    assert len(rows)==count,folder
    for row in rows:
        h,n=row.split('  ',1); live=(anchor/n).resolve(); saved=snap/live.relative_to(r)
        if saved.is_file(): assert live.read_bytes().startswith(saved.read_bytes()),live
        assert sha256((saved if saved.is_file() else live).read_bytes()).hexdigest()==h,live
    print(f'{folder.name} {count}/{count} PASS')
