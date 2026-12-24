"""只消费已封存的左侧成功补录。"""
from pathlib import Path
import os,sys,time,hashlib,json
os.environ['M2_MODE']='PHONE_TELEOP'
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'m2_025'))
import audit25 as a
a.root=a.runs/'M2-026/phone-demo'
os.chdir(a.root)
while True:
 try:s=a.read('current.json')
 except (ValueError,OSError):time.sleep(2);continue
 if s['error'] or s['closed']:break
 time.sleep(2)
assert s['closed'] and not s['error'] and len(s['wins'])==1
ep=s['wins'][0];p=Path('episodes')/ep
o=a.read(p/'outcome.json');c=Path(o['connection'])
l=a.read(c/'session.json')
assert l['closed'] and l['reason'] in ('USER_STOP',None,'') and not l.get('reader_reason') and not l['serial_errors']
assert l['motion_commands']==l['torque_commands']==0
raw=(c/'rx.bin').read_bytes();b=(p/'rx.bin').read_bytes()
assert hashlib.sha256(raw).hexdigest()==l['raw_sha256'] and b and raw[o['rx_offset']:o['rx_offset']+len(b)]==b
a.audit(p)
print('已核对，需按画面复核是否主动张开和撤离。')
