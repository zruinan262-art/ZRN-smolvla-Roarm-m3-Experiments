"""M3S-PHONE-003 只在独立的 127.0.0.1 随机端口模拟配对，测试不读写现场会话。"""
import sys, os, json, ipaddress, subprocess, hashlib
from pathlib import Path
import receiver
from viewer import local_server
src=Path('/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/m3_web_page.h')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='d8e2abb2784084369adb498f66dcfdd1e83a562c5698d38346dd44973ac14b93'
here=Path(__file__).resolve().parent
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import threading
class Fixture(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path!='/':return self.send_error(404)
        raw='\n'.join(src.read_text().splitlines()[1:361])
        assert '<script' not in raw and 'cmdInit(' not in raw
        body=(raw+'</div></div></div></section></div></main></body></html>').encode()
        self.send_response(200)
        self.send_header('Content-Type','text/html;charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
stub=ThreadingHTTPServer(('127.0.0.1',0),Fixture)
threading.Thread(target=stub.serve_forever,daemon=True).start()
fixture='http://127.0.0.1:'+str(stub.server_port)
old=receiver.Receiver.reply
def report(self,status,*a,**kw):
    if self.path in ['/join','/pair']:print('http',self.path,self.headers.get('Origin'),status,flush=True)
    return old(self,status,*a,**kw)
receiver.Receiver.reply=report
server=receiver.receive_server('127.0.0.1',0,(fixture,),ipaddress.ip_network('127.0.0.0/8'))
phone='http://'+server.authority
view=local_server(lambda:dict(server.session.snapshot(),pin=server.session.pin,address=phone),0)
try:
    args=dict(phone=phone,display='http://'+view.authority,source=str(src),fixture=fixture)
    proc=subprocess.run(['node',str(here/'check003.cjs')],input=json.dumps(args),text=True,capture_output=True,timeout=42)
    if proc.returncode:print(proc.stderr[:400]);sys.exit(1)
    result=json.loads(proc.stdout)
    assert server.session.snapshot()['total']==13
    result['hashes']={n:hashlib.sha256((here/n).read_bytes()).hexdigest() for n in ('receiver.py','sender.js','dashboard.html','viewer.py','check003.cjs')}
    print(json.dumps(result))
finally:
    for s in (server,view,stub):s.shutdown();s.server_close()
