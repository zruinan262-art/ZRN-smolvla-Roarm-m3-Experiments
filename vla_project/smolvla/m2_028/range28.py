"""对照 025 至 027 五次手机遥操作会话，按回包字节偏移核对 J6。"""
from source28 import *
sessions=[]
for n in (25,26,27):
 for path in sorted((runs/f'M2-0{n}/phone-demo').glob('connection-*/session.json')):
  s=read(path);raw=path.with_name('rx.bin').read_bytes()
  angles=[]
  for r in s['requests']:
   if not r['valid']:continue
   x=r['rx_offset'];reply=json.loads(raw[x:x+r['rx_length']])
   angle=math.pi-reply['g']
   assert reply['T']==1051 and abs(angle-r['decoded']['q'][5])<1e-8
   angles.append(angle)
  if not angles:continue
  sessions.append(dict(session=str(path.relative_to(runs)),valid=len(angles),min_deg=math.degrees(min(angles)),max_deg=math.degrees(max(angles)),above_old=sum(q>1.5 for q in angles),above_new=sum(q>bounds[5][1]+1e-8 for q in angles)))
  print(sessions[-1])
assert len(sessions)==5 and all(not s['above_new'] for s in sessions)
save(out/'model/sessions.json',sessions)
