"""本机示教台。只显示内存中最后一帧，唯一写操作是请求关闭本次相机。"""
import json
import os
import queue
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import cv2
from desk import render


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def allowed(self):
        return (self.client_address[0] == '127.0.0.1'
                and self.headers.get('Host') == self.server.panel.address
                and self.headers.get('Sec-Fetch-Site', 'none') in ('none', 'same-origin'))

    def reply(self, status, body=b'', content='text/plain', meta=None):
        self.send_response(status)
        self.send_header('Content-Type', content)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store, private')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        if meta is not None:
            self.send_header('X-M1', json.dumps(meta, separators=(',', ':'), allow_nan=False))
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self):
        if not self.allowed():
            return self.reply(403)
        ui = self.server.panel
        if self.path == '/':
            return self.reply(200, ui.html, 'text/html; charset=utf-8')
        loc = urlsplit(self.path)
        if loc.path != '/frame' or self.headers.get('X-Observe') != 'M1':
            return self.reply(404)
        try:
            query = parse_qs(loc.query, max_num_fields=2)
            shown = int(query['shown'][0])
            visible = query['visible'][0] == '1'
        except (ValueError, KeyError):
            return self.reply(400)
        meta, frame = ui.read(shown, visible)
        return self.reply(200 if frame else 204, frame, 'image/jpeg', meta)

    def do_POST(self):
        ui = self.server.panel
        if (not self.allowed() or self.path != '/close' or self.headers.get('X-Observe') != 'M1'
                or self.headers.get('Origin') != 'http://' + ui.address):
            return self.reply(403)
        ui.stop.set()
        self.reply(200 if ui.released.wait(4) else 503)


class Panel:
    def __init__(self, folder, roi, port, *, observation=None):
        self.folder, self.roi, self.port = folder, roi, port
        self.observation = observation  # 纯相机入口始终为 None，网页无法添加输入源。
        self.html = render()
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.srv.panel = self
        self.address = '127.0.0.1:' + str(self.srv.server_port)
        self.stop, self.released = threading.Event(), threading.Event()
        self.lock = threading.Lock()
        self.latest = queue.Queue(1)
        self.seen = self.visible = self.acks = self.last = self.count = self.published = 0
        self.received = self.incoming = self.at = time.monotonic()
        self.stage, self.shot, self.error = 'WAIT', None, None
        self.free = shutil.disk_usage(folder).free
        self.worker = threading.Thread(target=self.encode, daemon=True)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)

    def start(self):
        self.worker.start()
        self.thread.start()

    def push(self, frame, seq, timestamp, wall, hz):
        # 压缩慢时只跳过预览，绝不阻塞原始采集或改变采样时间。
        if timestamp - self.last < 76_000_000:
            return
        try:
            self.latest.put_nowait((frame, seq, timestamp, wall, hz, self.stage))
            self.last = timestamp
        except queue.Full:
            pass

    def encode(self):
        try:
            while not self.stop.is_set():
                try:
                    frame, seq, ts, wall, hz, stage = self.latest.get(timeout=.3)
                except queue.Empty:
                    continue
                region = self.roi
                x, y, w, h = region
                light = cv2.cvtColor(frame[y:y+h:4, x:x+w:4], cv2.COLOR_BGR2GRAY).mean()
                ok, data = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 77])
                if not ok:
                    raise ValueError('PREVIEW_ENCODE_FAILED')
                info = dict(seq=seq, utc_ms=wall // 1_000_000, hz=hz, luma=round(float(light), 2))
                with self.lock:
                    if self.stage == stage and self.roi == region:
                        self.shot = (info, data.tobytes(), ts)
                        self.published += 1
        except Exception as exc:
            self.error = type(exc).__name__
            self.stop.set()

    def set_stage(self, stage):
        with self.lock:
            self.stage = stage
            if stage in ('WAIT', 'RESTART', 'STOPPED'):
                self.shot = None

    def reload_preview(self, region):
        with self.lock:
            if self.stage != 'PREVIEW':
                raise RuntimeError('ROI_LOCKED_DURING_RECORDING')
            self.roi, self.shot = region, None

    def read(self, shown, visible):
        with self.lock:
            self.received = time.monotonic()
            info = dict(seq=0, age=None, free=self.free, count=self.count, stage=self.stage,
                        port=self.port, roi=self.roi, joint=None)
            if not self.shot:
                return info, b''
            latest, frame, ts = self.shot
            info.update(latest, age=round((time.monotonic_ns() - ts) / 1e6, 2))
            if self.observation is not None and info['age'] <= 80:
                info['joint'] = self.observation(ts)
            if self.seen < shown <= info['seq']:
                self.acks += 1
                self.seen = shown
                if visible:
                    self.visible += 1
            return info, b'' if info['age'] > 1000 or shown == info['seq'] else frame

    def summary(self):
        with self.lock:
            return dict(pid=os.getpid(), url='http://' + self.address + '/', stage=self.stage, roi=self.roi,
                        saved=self.count, displayed_source_seq=self.seen, display_acks=self.acks,
                        visible_acks=self.visible, published=self.published, free_bytes=self.free,
                        latest=None if not self.shot else self.shot[0],
                        client_age_s=round(time.monotonic()-self.received, 3), encode_error=self.error)

    def close(self):
        self.stop.set()
        self.set_stage('STOPPED')
        self.released.set()
        self.srv.shutdown()
        self.srv.server_close()
        self.worker.join(timeout=1)
