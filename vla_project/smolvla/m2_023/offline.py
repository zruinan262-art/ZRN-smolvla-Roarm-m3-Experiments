"""仅本机模拟档案工作台。保存使用原始输入流的前缀，不改动源档。"""
from dual import *
from http.server import BaseHTTPRequestHandler,HTTPServer
from live import Live,synthetic
from panel import archive
import uuid
live=Live(profile,synthetic)
def save_take(msg):
 name=msg['source'];keys=['normal','fault','mixed','single']
 if name not in keys or msg['outcome'] not in ('成功','失败') or msg['layout'] not in 'ABCDE' or len(msg['layout'])!=1:raise ValueError
 d=Path('synthetic')/name;t=json.loads((d/'task.json').read_text())
 count=len(msg['slots'])
 if not 1<=count<=30 or msg['slots']!=list(range(count)):raise ValueError
 dst=Path('episodes');dst.mkdir(exist_ok=True)
 rec=Take(dst/('SIM-'+uuid.uuid4().hex[:12]),t['cameras'],'SYNTHETIC',t['start_ns'],msg['code'],msg['layout'])
 for k,cfg in rec.cfg.items():
  for f in readlines(d/(k+'.jsonl')):
   if f['camera_ns']>=rec.start+count*PERIOD:break
   rec.image(k,cfg['identity'],f['seq'],f['camera_ns'],(d/f['image']).read_bytes(),f['source_ns'])
 for r in readlines(d/'sync.jsonl')[:count]:
  if r['state']:rec.state(r['state'],r['state']['late'])
 rec.stop(count,msg['outcome'])
 return str(rec.path)
class Panel(BaseHTTPRequestHandler):
 def send(self,b,kind):
  self.send_response(200);self.send_header('Content-Type',kind);self.end_headers();self.wfile.write(b)
 def do_GET(self):
  import re
  if self.path=='/history':
   paths=[d.name for d in sorted(Path('episodes').glob('SIM-*')) if (d/'outcome.json').is_file()]
   return self.send(json.dumps(paths).encode(),'application/json')
  if re.fullmatch('/history/SIM-[0-9a-f]{12}',self.path):
   d=Path('episodes')/self.path.split('/')[-1]
   if (d/'outcome.json').is_file():return self.send(json.dumps(archive(d)).encode(),'application/json')
  if self.path=='/live'  and live.rec:return self.send(json.dumps(live.status()).encode(),'application/json')
  if re.fullmatch('/episodes/SIM-[0-9a-f]{12}/(front|wrist)/[0-9]{7}.jpg',self.path):return self.send(Path(self.path[1:]).read_bytes(),'image/jpeg')
  if self.path=='/':return self.send(Path('index.html').read_bytes(),'text/html;charset=utf-8')
  if re.fullmatch('/synthetic/(normal|mixed|fault|single|history38)/(front|wrist)/[0-9]{7}.jpg',self.path):return self.send(Path(self.path[1:]).read_bytes(),'image/jpeg')
  if re.fullmatch('/M2-011/HUMAN_ASSISTED/EP-[0-9]{6}/review.html',self.path):return self.send(Path('..'+self.path).read_bytes(),'text/html;charset=utf-8')
  self.send_error(404)
 def do_POST(self):
  if self.path not in ('/save','/begin','/finish') or self.headers.get('Origin')!='http://127.0.0.1:'+str(self.server.server_port):return self.send_error(403)
  try:
   n=int(self.headers['Content-Length'])
   if n>4096 or n<=0:raise ValueError
   msg=json.loads(self.rfile.read(n))
   if self.path=='/begin':live.begin(msg);path='ok'
   elif self.path=='/finish':path=live.finish(msg['outcome'])
   else:path=save_take(msg)
  except (KeyError,ValueError,TypeError):return self.send_error(400)
  self.send(path.encode(),'text/plain')
if __name__=='__main__':
 with HTTPServer(('127.0.0.1',0),Panel) as server:
  print('http://127.0.0.1:'+str(server.server_port),flush=True)
  try:server.serve_forever()
  finally:
   if live.rec:live.finish('放弃')
