"""本机待机服务，只转接 M1 现有预览。没有串口、扭矩或授权路由。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from record_m2 import ROOT,SOURCE,e,Recorder,require,MS
from ui_m2 import page
from preview import Handler,ThreadingHTTPServer
import os,time,json,http.client

class Request(Handler):
    def do_GET(self):
        ui=self.server.panel
        if not self.allowed():return self.reply(403)
        if self.path=="/status" and self.headers.get("X-Observe")=="M2":
            return self.reply(200,json.dumps(ui.rec.status()).encode(),"application/json")
        if self.path=="/review":
            if not ui.rec.status()["review"]:return self.reply(404)
            return self.reply(200,(ui.rec.path/"review.html").read_bytes(),"text/html; charset=utf-8")
        try:super().do_GET()
        except (OSError,http.client.HTTPException,ValueError,RuntimeError,KeyError):
            self.reply(503)

    def do_POST(self):
        ui=self.server.panel
        if (not self.allowed() or self.headers.get("X-Observe")!="M2"
            or self.headers.get("Origin")!="http://"+ui.address
            or self.path not in ("/start","/stop","/save","/discard","/exit")):
            return self.reply(403)
        try:
            action=self.path[1:]
            if action=="exit":
                require(ui.rec.phase in ("locked","saved","discarded","ready","fault"),"PENDING")
                self.reply(200)
                self.server.shutdown()
                return
            ui.rec.command(action)
            self.reply(200,json.dumps(ui.rec.status()).encode(),"application/json")
        except (OSError,RuntimeError,ValueError):
            self.reply(409)

def source():
    state=e.read(SOURCE/"current.json")
    require(state["pid"]==20324 and state["url"]=="http://127.0.0.1:55909/" and
            state["id"]=="M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001" and state["rx08"]["phase"]=="CLOSED"
            and state["roi"]==list(e.ACTIVE_XYWH) and state["stage"]!="STOPPED" and
            abs(time.time_ns()//MS-state["latest"]["utc_ms"])<4000,"OWNER")

def preview_only(shown,visible):
    con=http.client.HTTPConnection("127.0.0.1",55909,timeout=2)
    try:
        con.request("GET",f"/frame?shown={int(shown)}&visible={int(visible)}",headers={"X-Observe":"M1"})
        resp=con.getresponse()
        require(resp.status in (200,204),"NO_FRAME")
        meta=json.loads(resp.getheader("X-M1"))
        raw=resp.read(4*1024*1024)
        require(meta["roi"]==list(e.ACTIVE_XYWH) and meta["rx08"]["phase"]=="CLOSED","PREVIEW_ONLY")
        meta.update(count=0,port=None,joint=None)
        return meta,raw
    finally:con.close()

class Panel:
    def __init__(self,rec,feed,port=0):
        self.rec,self.feed=rec,feed
        self.html=page()
        self.srv=ThreadingHTTPServer(("127.0.0.1",port),Request)
        self.srv.panel=self
        self.address="127.0.0.1:"+str(self.srv.server_port)
        self.acks=self.last=self.visible=0
        self.report=time.monotonic()
    def read(self,shown,visible):
        meta,data=self.feed(shown,visible)
        info=self.rec.status()
        meta["count"]=info["count"]
        if self.feed is preview_only:
            meta.pop("rx08",None)
        if self.last<shown<=meta["seq"]:
            self.acks+=1
            self.visible+=int(visible)
            self.last=shown
        if time.monotonic()-self.report>2:
            self.report=time.monotonic()
            if self.feed is not preview_only:return meta,data
            source()
            temp=ROOT/"panel.pending"
            temp.write_text(json.dumps(dict(utc=e.rx.utc(),url="http://"+self.address+"/",
                pid=os.getpid(),displayed=shown,acks=self.acks,visible=self.visible,phase=info["phase"],
                hz=meta["hz"],roi=meta["roi"],age_ms=meta["age"])),encoding="utf8")
            try:temp.replace(ROOT/"panel.json")
            except PermissionError:pass
        return meta,data

if __name__=="__main__":
    require(os.name=="nt" and sys.flags.isolated and len(sys.argv)==1,"WINDOWS")
    source()
    ui=Panel(Recorder(),preview_only)
    with ui.srv:
        url="http://"+ui.address+"/"
        print(url,flush=True)
        os.startfile(url)
        ui.srv.serve_forever()
