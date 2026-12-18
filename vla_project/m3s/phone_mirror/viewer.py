"""M3S-PHONE-003 本机只读看板。没有机械臂客户端或控制接口。"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
import sys
import subprocess
import webbrowser

HERE = Path(__file__).resolve().parent
STATE = HERE / 'current-view.json'
PORT = 58397


def state():
    """只读 Windows 接收端的展示副本，过期后不再显示在线。"""
    try:
        age = time.time() - STATE.stat().st_mtime
        if not -3 <= age <= 6 or STATE.stat().st_size > 32000:
            return {}
        item = json.loads(STATE.read_text(encoding='utf-8'))
        if item.get('id') != 'M3S-PHONE-003':
            return {}
        return {k: item[k] for k in ('receiver', 'connected', 'paired', 'watching', 'total', 'short',
                'long', 'cancel', 'counts', 'history') if k in item}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


class Local(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, content=b'', mime='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        if content:
            self.wfile.write(content)

    def valid(self):
        return self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==self.server.authority

    def do_GET(self):
        if not self.valid():
            return self.reply(403)
        if self.path == '/':
            return self.reply(200, (HERE / 'dashboard.html').read_bytes(), 'text/html')
        if self.path == '/state':
            data = self.server.status_fn()
            return self.reply(200, json.dumps(data, allow_nan=False).encode(), 'application/json')
        self.reply(404)

    def do_POST(self):
        if (not self.valid() or self.headers.get('Origin') != 'http://' + self.server.authority
                or self.headers.get('X-M3S-View') != 'close' or self.path != '/stop'):
            return self.reply(403)
        self.reply(200)
        self.server.stop_view.set()


def local_server(status_fn, port=PORT):
    server = ThreadingHTTPServer(('127.0.0.1', port), Local)
    server.authority = '127.0.0.1:' + str(server.server_port)
    server.status_fn = status_fn
    server.stop_view = threading.Event()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def run():
    server = local_server(state)
    url = 'http://' + server.authority + '/'
    print('M3S-PHONE-003  local desktop  ' + url, flush=True)
    proc = None
    try:
        if len(sys.argv)==3 and sys.argv[1]=='--browser':
            # 临时独立窗口，关闭窗口即停止 WSL 本地显示端。禁止加载外部网页和同步数据。
            from tempfile import TemporaryDirectory
            with TemporaryDirectory(prefix='m3s-local-view-') as userdir:
                proc = subprocess.Popen([sys.argv[2], '--app='+url,'--user-data-dir='+userdir,
                       '--window-size=1260,850','--window-position=64,46','--no-first-run',
                       '--no-default-browser-check','--disable-background-networking',
                       '--disable-sync','--disable-extensions','--disable-component-update',
                       '--disable-default-apps','--disable-features=Translate'],
                       stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
                while proc.poll() is None:
                    if server.stop_view.wait(.4):
                        proc.terminate()
                        proc.wait(timeout=5)
                        break
                if proc.returncode not in (0,-15):
                    print('Window exit', proc.returncode, flush=True)
        else:
            webbrowser.open(url)
            server.stop_view.wait()
    except KeyboardInterrupt:
        pass
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    run()
