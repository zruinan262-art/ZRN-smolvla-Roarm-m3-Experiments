"""002 · 电脑端回环模拟站。无设备地址、通用命令、文件上传、解锁或真实输入入口。"""
from __future__ import annotations

from m2 import *
from drag import VirtualSource, Capture, ANNOTATIONS, LABELS, UNLABELED, inspect_drag
from types import SimpleNamespace
from session_store import recover, INDEX, LIVE
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import signal
import threading
import cv2
import numpy as np
from urllib.parse import unquote, urlsplit

cv2.setNumThreads(1)
LEASE=1.5
ACTIVE=("RECORDING","SAVING")


class Station:
    """每次 START 消耗独立票据。标记和停止必须与当前回合、窗口及单调请求号匹配。"""
    def __init__(self):
        self.source=VirtualSource()
        self.lock=threading.RLock()
        self.state="READY"
        self.ticket=next_id("start")
        self.owner=""
        self.seq=-1
        self.worker=None
        self.session=None
        self.wake=threading.Event()
        self.result=None
        self.err=""
        self.stop_reason=""
        self.shutdown=False

    @staticmethod
    def summary(result):
        fields=("episode","relative_path","paired_frames","outcome","reason","manual_annotation_only",
                "observation_check","issues","annotations","readback","actual_targets","training_eligible")
        return {k:result[k] for k in fields}

    def reopen(self,episode):
        """按 ID 复核上次保存的片段。网页只允许显示同源且逐帧摘要、关节和时戳一致的前缀。"""
        check(self.state=="READY" and re.fullmatch("drag-[0-9a-f]{12}",episode),"INVALID_SAVED_ID")
        path=subpath(LIVE,episode)
        meta=read(path/"episode.json")
        check(meta["run"]==RUN and meta["input_digest"]==self.source.manifest_sha256,"FOREIGN_SOURCE")
        result=inspect_drag(path)
        n=result["paired_frames"]
        check(0<n<=self.source.n,"NO_IMAGES")
        for i,(image,sample) in enumerate(zip(records(path/"frames.jsonl"),records(path/"virtual_feedback.jsonl"),strict=True)):
            r,f,_=self.source.sample(i)
            check(image["sha256"]==self.source.frames[i]["sha256"] and
                  all(image[k]==v for k,v in f.items()) and all(sample[k]==v for k,v in r.items()),"MISMATCHED_MEDIA")
        self.session=SimpleNamespace(episode=episode,count=n,flags=records(path/"events.jsonl"),
              hidden=result["annotations"]["open_interval"],failure=result["annotations"]["manual_failure"])
        self.result=self.summary(result)
        self.state="SAVED"
        self.stop_reason=result["reason"]

    def snapshot(self,client=""):
        with self.lock:
            a=self.session
            status=dict(**FLAGS,state=self.state,total=self.source.n,episode=a.episode if a else None,
                ticket=self.ticket if self.state not in ACTIVE else None,owner=bool(client and client==self.owner),
                recorded=a.count if a else 0,error=self.err,result=self.result,
                issue=self.stop_reason,hidden=bool(a and a.hidden),failed=bool(a and a.failure),
                action_label=UNLABELED,events=[] if not a else
                  [dict(code=x["event"],frame=x["frame"],name=LABELS[x["event"]]) for x in a.flags
                   if x["event"] in LABELS])
            return status

    def op(self,obj):
        check(isinstance(obj,dict) and set(obj)=={"op","client","seq","scope","frame"} and
              isinstance(obj["client"],str) and re.fullmatch("[a-f0-9]{32}",obj["client"]) and
              type(obj["seq"]) is int and 0<=obj["seq"]<2**53 and type(obj["frame"]) is int,"BAD_REQUEST")
        event=obj["op"]
        client=obj["client"]
        with self.lock:
            check(not self.shutdown,"CLOSED")
            if event=="START":
                check(self.state not in ACTIVE and obj["scope"]==self.ticket,"BUSY_OR_STALE")
                guard_free()
                self.session=Capture(self.source)
                self.owner=client
                self.seq=obj["seq"]
                self.ticket=next_id("start")
                self.result=None
                self.stop_reason=self.err=""
                self.state="RECORDING"
                self.last=time.monotonic()
                self.wake.clear()
                self.worker=threading.Thread(target=self._collect,name="virtual-drag")
                self.worker.start()
            else:
                check(event in (*ANNOTATIONS,"STOP","LEAVE","HEARTBEAT"),"UNKNOWN_EVENT")
                check(self.state=="RECORDING" and not self.stop_reason and client==self.owner and
                      obj["scope"]==self.session.episode,"WRONG_SESSION")
                check(obj["seq"]>self.seq,"REPEATED_OR_OLD")
                check(time.monotonic()-self.last<=LEASE,"EXPIRED_SESSION")
                if event in ANNOTATIONS:
                    self.session.mark(event,obj["frame"])
                if event in ("STOP","LEAVE"):
                    self.stop_reason="STOP" if event=="STOP" else "WINDOW_CLOSED"
                    self.wake.set()
                self.seq=obj["seq"]
                self.last=time.monotonic()
            return self.snapshot(client)

    def _collect(self):
        a=self.session
        origin=time.monotonic()
        try:
            while True:
                with self.lock:
                    now=time.monotonic()
                    if not self.stop_reason:
                        if now-self.last>LEASE:
                            self.stop_reason="NO_HEARTBEAT"
                        elif a.count==self.source.n:
                            self.stop_reason="SOURCE_END"
                        elif a.log.error:
                            self.stop_reason="LOGGER_FAULT"
                    if self.stop_reason:
                        break
                    due=origin+a.count/self.source.fps
                    if now-due>.2:
                        self.stop_reason="HOST_OVERRUN"
                        break
                    if now>=due:
                        a.record()
                    wait=max(0,origin+a.count/self.source.fps-time.monotonic())
                self.wake.wait(min(wait,.05))
        except Exception as error:
            self.err=str(error)[:70] if isinstance(error,ValueError) else type(error).__name__
            self.stop_reason="FAULT"
        try:
            with self.lock:
                self.state="SAVING"
                a.close(self.stop_reason)
            result=a.finish()
            with self.lock:
                self.result=self.summary(result)
                self.state="SAVED" if not self.err else "FAULT"
        except Exception as error:
            with self.lock:
                self.err=str(error)[:70] if isinstance(error,ValueError) else type(error).__name__
                self.state="FAULT"

    def close(self):
        with self.lock:
            self.shutdown=True
            if self.state=="RECORDING" and not self.stop_reason:
                self.stop_reason="SERVICE_STOP"
            self.wake.set()
        if self.worker:
            self.worker.join()

    def picture(self,episode,i):
        with self.lock:
            check(self.session and self.session.episode==episode and 0<=i<self.session.count,"NOT_CAPTURED")
        # 仅提供已录帧。界面刷新可以降帧，源文件与 20 Hz 时间轴保持独立。
        _,_,jpg=self.source.sample(i)
        pixel=cv2.imdecode(np.frombuffer(jpg,np.uint8),cv2.IMREAD_REDUCED_COLOR_2)[2:529,400:944]
        cv2.putText(pixel,K,(10,28),cv2.FONT_HERSHEY_DUPLEX,.62,(70,53,24),1,cv2.LINE_AA)
        ok,b=cv2.imencode(".jpg",pixel,[cv2.IMWRITE_JPEG_QUALITY,84])
        check(ok,"PREVIEW_ENCODE")
        return b.tobytes()


def server(station,port):
    assets={"index.html":"text/html; charset=utf-8","验收报告.html":"text/html; charset=utf-8",
            "验收报告.md":"text/plain; charset=utf-8","replay/SYNTHETIC_TEST.mp4":"video/mp4",
            "replay/SYNTHETIC_TEST.webm":"video/webm","replay/key-000.jpg":"image/jpeg",
            "replay/drag.rrd":"application/octet-stream","replay/demo.rrd":"application/octet-stream",
            "replay/shadow.rrd":"application/octet-stream",
            "ui-capture.png":"image/png","ui-review.png":"image/png","ui-desk.png":"image/png",
            **{k+".json":"application/json" for k in ("drag","demo","motion-review","sampling","proxy","sdk","operation","protocol","dataset","tests","ui-test","followup",
              "serial","pty","pty-async","shadow","gravity","reopen")}}

    class Handler(BaseHTTPRequestHandler):
        timeout=3
        def log_message(self,*_):
            pass
        def send(self,data,mime="application/json",code=200,span=None):
            self.send_response(code)
            self.send_header("Content-Type",mime)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(data)))
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("Permissions-Policy","camera=(), microphone=(), serial=(), usb=(), geolocation=()")
            if mime.startswith("video/"):
                self.send_header("Accept-Ranges","bytes")
            if span:
                self.send_header("Content-Range",span)
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError,TimeoutError):
                pass
        def json(self,value,code=200):
            self.send(line(value).encode(),code=code)
        def do_GET(self):
            if self.headers.get("Host")!=self.server.local:
                return self.send_error(403)
            name=unquote(urlsplit(self.path).path)[1:] or "index.html"
            if name=="status":
                return self.json(station.snapshot(self.headers.get("X-Window","")))
            match=re.fullmatch("preview/(drag-[a-f0-9]{12})/([0-9]{1,4})",name)
            if match:
                try:
                    return self.send(station.picture(match[1],int(match[2])),"image/jpeg")
                except ValueError:
                    return self.send_error(404)
            if name not in assets:
                return self.send_error(404)
            file=OUT/name
            if file.resolve()!=file or not file.is_file():
                return self.send_error(404)
            size=file.stat().st_size
            first,last,span=0,size-1,None
            if self.headers.get("Range"):
                sub=re.fullmatch("bytes=([0-9]{1,12})-([0-9]{0,12})",self.headers["Range"])
                if not sub:
                    return self.send_error(416)
                first,last=int(sub[1]),min(last,int(sub[2]) if sub[2] else last)
                if first>last:
                    return self.send_error(416)
                span=f"bytes {first}-{last}/{size}"
            with file.open("rb") as f:
                f.seek(first)
                self.send(f.read(last-first+1),assets[name],206 if span else 200,span)
        def do_POST(self):
            size=self.headers.get("Content-Length","")
            if (self.path!="/session" or self.headers.get("Host")!=self.server.local or
                self.headers.get("Origin")!="http://"+self.server.local or
                self.headers.get("X-Recorder")!="drag-observe" or self.headers.get_content_type()!="application/json"
                or not re.fullmatch("[0-9]{1,3}",size) or not 1<=int(size)<=512 or self.headers.get("Transfer-Encoding")):
                return self.send_error(403)
            try:
                self.json(station.op(json.loads(self.rfile.read(int(size)))))
            except (KeyError,TypeError,OSError,ValueError) as e:
                self.json(dict(error=str(e)[:70] if type(e) is ValueError else "INVALID_REQUEST"),409)

    http=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    http.local="127.0.0.1:"+str(http.server_port)
    return http


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="cmd",required=True)
    serve=commands.add_parser("serve")
    serve.add_argument("--port",type=int,default=8766)
    serve.add_argument("--review",metavar="EPISODE",help="从 F 盘复核并打开已保存的合成回合")
    commands.add_parser("recover").add_argument("episode")
    arg=parser.parse_args()
    if arg.cmd=="recover":
        return recover(arg.episode)
    check((OUT/"index.html").is_file() and 0<=arg.port<65536,"UI_OR_PORT")
    station=Station()
    if arg.review:
        station.reopen(arg.review)
    def interrupt(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupt)
    with server(station,arg.port) as http:
        print("SYNTHETIC_TEST http://"+http.local+"/",flush=True)
        try:
            http.serve_forever(poll_interval=.1)
        except KeyboardInterrupt:
            pass
        finally:
            station.close()


if __name__=="__main__":
    main()
