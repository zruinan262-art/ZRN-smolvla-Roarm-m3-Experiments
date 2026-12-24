"""仅审核已封存的成功文件。连接关闭后再核对整段原始反馈。"""
from pathlib import Path
import os,sys,time,hashlib
os.environ['M2_MODE']='PHONE_TELEOP'
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'m2_025'))
import audit25 as a
a.root=a.runs/'M2-027/phone-demo'
os.chdir(a.root)
plan=a.read('../plan.json')
while True:
 try:s=a.read('current.json')
 except (ValueError,OSError):time.sleep(2);continue
 for i,ep in enumerate(s['wins']):
  p=Path('episodes')/ep
  assert a.read(p/'task.json')['layout']==plan['planned'][i]
  if not Path(ep+'-trace.json').exists():a.audit(p)
 if s['error'] or s['closed']:break
 time.sleep(3)
checked=[];raws={}
for ep in s['wins']:
 p=Path('episodes')/ep
 o=a.read(p/'outcome.json');c=Path(o['connection'])
 if c not in raws:
  l=a.read(c/'session.json')
  assert l['closed'] and l['motion_commands']==l['torque_commands']==0
  raw=(c/'rx.bin').read_bytes();assert hashlib.sha256(raw).hexdigest()==l['raw_sha256']
  raws[c]=(raw,l['reason'],l.get('reader_reason'),l['serial_errors'])
 raw,reason,reader,errors=raws[c]
 b=(p/'rx.bin').read_bytes()
 assert b and raw[o['rx_offset']:o['rx_offset']+len(b)]==b
 checked.append(dict(ep=ep,reason=reason,reader=reader,errors=errors,visual_review='pending'))
a.save('session-review.json',dict(closed=s['closed'],error=s['error'],checked=checked))
