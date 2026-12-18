"""M3S-PHONE-003 局域网只读接收器。仅接收白名单按键，不代理网页或访问控制板。"""
from collections import Counter, deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import base64
import html
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import threading
import time
import webbrowser

from viewer import HERE, STATE, local_server

LAN_PORT = 17623
NET = ipaddress.ip_network('192.168.72.0/24')
ROBOT = '192.0.2.113'
ORIGINS = ('http://' + ROBOT, 'http://192.168.4.1')
KEYS = ('B L','B R','S D','S U','E D','E U','W+ DG','W- UG','R+ DG','R- UG','G+ DG','G- UG',
        'X +','X -','Y +','Y -','Z +','Z -','T +','T -','R +','R -','G +','G -','INIT',
        'Torque OFF','Torque ON','DEFA OFF','DEFA ON','LED OFF','LED ON',
        'HORIZONTAL DRAG','VERTICAL DRAG','SEND','INPUT','MOVING CTRL','SET WIFI','PLANE','SLIDER')


def bookmark(base, origins=ORIGINS):
    text = (HERE/'sender.js').read_text(encoding='utf-8')
    text = text.replace('__COMPUTER__',base).replace('__ORIGINS__',json.dumps(origins))
    text = text.replace('__LABELS__',json.dumps(KEYS))
    # 去掉换行，保留各语句边界，避免书签解释器截断井号之后的内容。
    from urllib.parse import quote
    return 'javascript:' + quote(text, safe="(),;:=$!|[]{}+~'*/.-_")


def qr_data(url):
    """在内存中生成配对二维码。仅 Windows 本机页面可读取。"""
    try:
        import cv2
        mat=cv2.QRCodeEncoder_create().encode(url)
        mat=cv2.copyMakeBorder(mat,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
        ok,data=cv2.imencode('.png',cv2.resize(mat,None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST))
        if ok:return 'data:image/png;base64,'+base64.b64encode(data).decode('ascii')
    except Exception:
        pass
    return ''


def pairing_page(base,origins):
    code=html.escape(bookmark(base,origins))
    return ("""<!doctype html><html lang=zh-CN><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1"><title>RoArm · 只读配对</title>
<style>body{background:#edf4f3;color:#193d40;max-width:550px;margin:5vh auto;padding:17px;
font:16px/1.75 system-ui,sans-serif}main{padding:22px;border:1px solid #ddd;border-radius:16px;background:white}
h1{font-size:25px}b{color:#86510b}textarea{box-sizing:border-box;padding:10px;width:100%;background:#e6f0ef;font-size:13px}
li{padding:5px 0}</style><main><small>ROARM-M3-S / 只读配对</small><h1>手机与电脑配对</h1>
<div id="joining"><label>输入电脑显示的配对码<br><input id="pin" maxlength=8 inputmode=numeric autocomplete=off></label> <button id="connect">配对</button></div>
<p id="result" role=status></p>
<script>
const el=id=>document.getElementById(id);
const fragment=location.hash.slice(1);history.replaceState(null,"",location.pathname);
async function connect(pin){
 if(!/^[0-9]{8}$/.test(pin)){el("result").textContent="请输入八位数字";return}
 try{
   const r=await fetch("/pair",{method:"POST",credentials:"omit",cache:"no-store",referrerPolicy:"no-referrer",redirect:"error",body:JSON.stringify({pin})});
   if(!r.ok)throw Error();
   el("joining").hidden=true;el("pin").value="";
   el("result").textContent="手机与电脑配对成功。当前没有连接机械臂，也没有启动触摸记录。";
   el("steps").hidden=false;
 }catch{el("result").textContent="未配对，请核对电脑上的本次配对码。"}
}
el("connect").onclick=()=>connect(el("pin").value.trim());
if(fragment)connect(fragment);
</script>
<b>这里没有控制按键。设备故障未排除前，请勿试动。</b>
<details id="steps" hidden><summary>查看以后记录触摸的方法</summary><ol><li>在手机 Chrome 将本页加入书签，取名“看按键”。</li>
<li>复制下面的整段文字，编辑该书签，把网址完整替换为复制的内容，保存。</li>
<li>需要记录时，在已核实的原厂页地址栏输入“看按键”，选择该书签并输入电脑显示的临时配对码。无需按机械臂按钮。</li>
<li>再次使用书签或关闭原厂标签页即可停止。每次新会话使用新的配对码。</li></ol>
<textarea rows=4 readonly aria-label="只读记录书签">"""+code+"""</textarea>
<p>仅向这台电脑传送按键名、按压时长及时间。不会传送输入框内容或修改设备配置。仅在可信的私人局域网使用。</p></details></main></html>""").encode()


class Session:
    """每次启动生成新配对码。只保留最近记录和计数，不把配对码写入快照。"""
    def __init__(self):
        self.lock = threading.Lock()
        self.pin = '%08d' % secrets.randbelow(10**8)
        self.token = ''
        self.peer = None
        self.bound = None
        self.last = 0
        self.pulse = None
        self.expire = time.monotonic()+900
        self.counts = Counter()
        self.types = Counter()
        self.history = deque(maxlen=30)
        self.failures = deque(maxlen=10)

    def join(self, peer, data, pair_only=False):
        with self.lock:
            now = time.monotonic()
            if self.token or (self.bound and self.bound!=peer[0]) or now>self.expire or len(self.failures)>=10 and now-self.failures[0]<60:
                return None
            if (not isinstance(data,dict) or set(data)!={'pin'} or not isinstance(data['pin'],str)
                    or not re.fullmatch(r'[0-9]{8}',data['pin']) or not secrets.compare_digest(data['pin'],self.pin)):
                self.failures.append(now)
                return None
            self.bound=peer[0]
            if pair_only:
                return {'paired':True}
            self.peer = peer
            self.token = secrets.token_urlsafe(32)
            self.pin = ''
            return {'session':self.token}

    def events(self,peer,data):
        with self.lock:
            if (not self.token or self.peer!=peer or not isinstance(data,dict) or set(data)!={'token','events'}
                    or not isinstance(data['token'],str) or not data['token'].isascii()
                    or not secrets.compare_digest(self.token,data['token'])):
                return None
            batch=data['events']
            if type(batch) is not list or len(batch)>24:
                return None
            pending=[]
            nxt=self.last+1
            for item in batch:
                if type(item) is not list or len(item)!=5: return None
                seq,name,start,dur,cancel=item
                if (type(seq) is not int or not 1<=seq<=10**9 or name not in KEYS
                        or type(start) is not int or not 1_577_836_800_000<=start<4_102_444_800_000
                        or type(dur) is not int or not 0<=dur<=3600000 or type(cancel) is not bool):
                    return None
                if seq<=self.last: continue
                if seq!=nxt:return None
                pending.append(item)
                nxt+=1
            # 整批校验后再更新。重复请求只返回确认，不会重复计数。
            for seq,name,start,dur,cancel in pending:
                kind='取消' if cancel else ('短按' if dur<500 else '长按')
                self.types[kind]+=1
                if not cancel:self.counts[name]+=1
                self.history.appendleft(dict(name=name,kind=kind,duration=dur,
                    time=datetime.fromtimestamp(start/1000).strftime('%H:%M:%S.%f')[:-3]))
                self.last=seq
            self.pulse=time.monotonic()
            return {'last':self.last}

    def snapshot(self):
        with self.lock:
            if not self.token and time.monotonic()>self.expire:
                self.pin='%08d'%secrets.randbelow(10**8)
                self.expire=time.monotonic()+900
            return dict(id='M3S-PHONE-003',receiver=True,paired=bool(self.bound),watching=bool(self.peer),
                        connected=self.pulse is not None and time.monotonic()-self.pulse<6,
                        total=sum(self.counts.values()),short=self.types['短按'],long=self.types['长按'],
                        cancel=self.types['取消'],counts=dict(self.counts),history=list(self.history))


class Receiver(BaseHTTPRequestHandler):
    """仅接受本地配对页面和两种数据包，不提供控制路径、文件浏览或任意 URL 转发。"""
    def log_message(self,*args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(4)

    def valid(self,origin=False):
        return (ipaddress.ip_address(self.client_address[0]) in self.server.net
                and self.headers.get('Host')==self.server.authority
                and (not origin or self.headers.get('Origin') in self.server.origins))

    def reply(self,code,payload=b'',mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if self.valid(True):
            self.send_header('Access-Control-Allow-Origin',self.headers['Origin'])
            self.send_header('Vary','Origin')
            self.send_header('Access-Control-Allow-Methods','POST')
            self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        if payload:self.wfile.write(payload)

    def do_GET(self):
        if self.path!='/' or not self.valid():return self.reply(404)
        self.reply(200,self.server.welcome,'text/html')

    def do_OPTIONS(self):
        self.reply(204 if self.path in ('/join','/events') and self.valid(True) else 403)

    def do_POST(self):
        if self.path=='/pair':
            if not self.valid() or self.headers.get('Origin')!='http://'+self.server.authority:
                return self.reply(403)
        elif not self.valid(True) or self.path not in ('/join','/events'):
            return self.reply(403)
        if (self.headers.get_content_type()!='text/plain' or self.headers.get('Transfer-Encoding')
                or len(self.headers.get_all('Content-Length',[]))!=1):
            return self.reply(400)
        try:
            n=int(self.headers['Content-Length'])
            if not 1<=n<=8192:return self.reply(413)
            data=json.loads(self.rfile.read(n).decode('utf-8'))
        except (ValueError,RecursionError,OSError):
            return self.reply(400)
        session=self.server.session
        peer=(self.client_address[0],self.headers['Origin'])
        result=session.events(peer,data) if self.path=='/events' else session.join(peer,data,self.path=='/pair')
        if result is None:return self.reply(403)
        self.reply(200,json.dumps(result).encode())


def receive_server(host,port=LAN_PORT,origins=ORIGINS,net=NET):
    if ipaddress.ip_address(host) not in net or host == ROBOT:
        raise ValueError('请使用电脑本机的局域网地址')
    server=ThreadingHTTPServer((host,port),Receiver)
    server.session=Session()
    server.net=net
    server.origins=origins
    server.authority=host+':'+str(server.server_port)
    server.welcome=pairing_page('http://'+server.authority,origins)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


def local_ip():
    ips={result[4][0] for result in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET)}
    valid=[ip for ip in ips if ipaddress.ip_address(ip) in NET and ip!=ROBOT]
    if len(valid)!=1:
        raise RuntimeError('电脑应有一个 192.168.72.x 局域网地址。未启动手机接收端。')
    return valid[0]


def serve():
    server=receive_server(local_ip())
    view=None
    temp=STATE.with_suffix('.tmp')
    try:
        qr_cache=['','']
        def desktop():
            current=server.session.snapshot()
            address='http://'+server.authority+'/'
            pin=server.session.pin
            if pin!=qr_cache[0]:
                qr_cache[:]=[pin,qr_data(address+'#'+pin) if pin else '']
            current.update(pin=pin,address=address,qr=qr_cache[1] if not current['paired'] else '')
            return current
        try:view=local_server(desktop)
        except OSError:view=local_server(desktop,0)
        url='http://'+view.authority+'/'
        print('本机看板  '+url+'\n点击关闭接收端或在本窗口按 Ctrl+C 结束会话。',flush=True)
        webbrowser.open(url)
        while not view.stop_view.is_set():
            snap=server.session.snapshot()
            try:
                temp.write_text(json.dumps(snap),encoding='utf-8')
                os.replace(temp,STATE)
            except PermissionError:
                pass
            view.stop_view.wait(.55)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
        if view:
            view.shutdown()
            view.server_close()
        for p in (STATE,temp):
            try:p.unlink(missing_ok=True)
            except OSError:pass


if __name__=='__main__':
    try:serve()
    except (RuntimeError,OSError) as exc:
        print('启动失败',str(exc))
        raise SystemExit(1)

