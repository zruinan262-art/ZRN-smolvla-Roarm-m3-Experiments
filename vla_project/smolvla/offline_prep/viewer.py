"""001.5 生成 file:// 可用的中文报告。只有显式 REPLAY 模式允许本地重新推理。"""
from __future__ import annotations

import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import threading
from urllib.parse import quote,unquote,urlsplit
import uuid

import numpy as np

from common import PROJECT,BASE,DEMO,OUT,NS,TASK,LOCK,STATE,read,records,sha,inside
from compare import validate,selected_indices
from protocol import SYN,require
from train_gate import TRAIN_RUNS, check_plan, real_dataset, recorded_step

SOURCE=Path(__file__).parent
ROOT="/"+OUT.relative_to(BASE).as_posix()+"/"
ALLOWED=set()


def rel(path):
    p=inside(path,BASE)
    ALLOWED.add(p)
    return quote(os.path.relpath(p,OUT),safe="/-._")


def movie_info():
    rows=records(DEMO/"frames.jsonl")
    camera=np.array([r["camera"]["monotonic_ns"] for r in rows],dtype=np.int64)
    t=(camera-camera[0])/NS
    host=np.array([r["host_rx_ns"] for r in rows])
    points=[]
    for x in records(DEMO/"states.jsonl"):
        r=x["received_monotonic_ns"]
        i=np.argmin(abs(host-r))
        points.append([round(float(np.interp(r,host,t)),6),x["positions_rad"],round(float(host[i]-r)/1e6,3)])
    presses=read(DEMO/"review/button-analysis.json")
    keys=[[r["t0"],r["t1"],r["no"],r["name"]] for r in presses["presses"]]
    cut=read(DEMO/"review/video.json")
    mp4=OUT/"replay/phone-3fImHJ4k-full.mp4"
    meta=read(mp4.with_suffix(".json")) if mp4.is_file() else None
    if meta:
        require(meta["timestamps_readback"] and len(rows)==meta["original_frames"],"MOVIE")
    return dict(camera_s=float(t[-1]),states=points,keys=keys,
            start_kst="13:33:58.907",phone_s=presses["duration"],
            clip_start=(cut["first_camera_wall_ns"]-rows[0]["camera"]["wall_ns"])/NS,
            gap_slates=meta["gap_slates"] if meta else [],mp4=rel(mp4) if meta else "",
            webm=rel(mp4.with_suffix(".webm")) if mp4.with_suffix(".webm.json").is_file() else "",
            clip=rel(DEMO/"review/phone-demo.webm"),keys_mp4=rel(DEMO/"review/phone-keys.mp4"),
            keys_webm=rel(DEMO/"review/phone-keys.webm"))


def trace_item(path,embed=False):
    t=read(path)
    raw=inside(t["archive"],BASE)
    thumb=path.with_suffix(".png")
    require(sha(raw)==t["image_sha256"] and all(t[k]==v for k,v in LOCK.items()) and
            t["checks"]["decision"]=="REJECT_LOCKED" and t["dispatch"]=="NOT_SENT","TRACE_INTEGRITY")
    for key,p,mime in [("archive",raw,"jpeg"),("processed",thumb,"png")]:
        t[key]="data:image/"+mime+";base64,"+base64.b64encode(p.read_bytes()).decode() if embed else rel(p)
    t["log"]=str(path) if embed else rel(path)
    return t


def data(serving=False,run=None):
    info=read(OUT/"trace/summary.json")
    cover=read(OUT/"coverage.json")
    trials=[trace_item(OUT/"trace"/(name+".json")) for name in info["sample_ids"]]
    synth=[]
    for file in sorted((OUT/SYN/"comparison").glob("*.json")):
        doc=read(file)
        validate(doc)
        require(doc["source"]==SYN,"DEMO_SOURCE")
        synth.append(dict(doc=doc,file=rel(file)))
    synth.sort(key=lambda s:["接近","闭合前","抬升","入筐前","释放前"].index(s["doc"]["phase"]))
    assert all(row["task"]==TASK for row in trials)
    files={"coverage":OUT/"coverage.png","rrd":OUT/"replay/phone-3fImHJ4k.rrd",
          "rrd_proof":OUT/"replay/phone-3fImHJ4k.readback.json","audit":OUT/"audit.json",
          "coverage_json":OUT/"coverage.json","trace_summary":OUT/"trace/summary.json",
          "original":PROJECT/"docs/SmolVLA-Viewer.html","md":PROJECT/"docs/M3S-SMOL-TRAIN-001.md",
          "report":OUT/"验收报告.html","instructions":OUT/"操作卡.html","proof":OUT/"preflight.json",
          "monitor":OUT/"tensorboard.json","basket":DEMO/"review/basket.jpg",
          "capture_ui":PROJECT/"reports/capture-browser-009/capture-annotate.png",
          "clip":DEMO/"review/phone-demo.mp4","ready":OUT/"readiness.json",
          "verification":PROJECT/"datasets"/SYN/"check20-v2/verified.json"}
    links={k:rel(p) for k,p in files.items()}
    for title in ("验收报告","操作卡","采集协议","运行说明"):
        for ext in ("md","html"):
            rel(OUT/(title+"."+ext))
    profile=read(OUT/"readiness.json")
    profile["parameters"]=info["parameters"]
    result=dict(summary=info,coverage=cover,video=movie_info(),traces=trials,links=links,demos=synth,
                profile=profile,serving=serving,task=TASK,run=None,**LOCK)
    if run:
        config=check_plan(read(run/"plan.json"))
        real=real_dataset(config)
        samples=[dict(id=p["sample_id"],label=p["episode"]+" · "+p["phase"]+" · "+str(p["frame"]))
                 for p in selected_indices(real/"validation")]
        ck=[]
        for k in sorted({0,config["max_steps"],*range(config["save_every"],config["max_steps"],config["save_every"])}):
            try:
                path=recorded_step(run,k)
            except FileNotFoundError:
                continue
            if (path/"hashes.json").exists() and read(path/"state.json")["config"]==config:
                ck.append(k)
        result["run"]=dict(name=run.name,base=config["base_id"],samples=samples,checkpoints=ck,
                            metrics=records(run/"metrics.jsonl") if (run/"metrics.jsonl").exists() else [])
    return result


def render(payload):
    encoded=json.dumps(payload,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    encoded=encoded.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    page=(SOURCE/"viewer.html").read_text(encoding="utf-8")
    page=page.replace("{{STYLE}}",(SOURCE/"viewer.css").read_text(encoding="utf-8"))
    page=page.replace("{{SCRIPT}}",(SOURCE/"viewer.js").read_text(encoding="utf-8"))
    return page.replace("{{PAYLOAD}}",encoded).encode()


def serve(port,run):
    """仅开放固定报告、固定本地媒体和显式选择的验证样本。没有通用文件服务或控制 API。"""
    from train_gate import validate_base, TRANSFER, SOURCES
    from offline import BACKBONE
    # 只有选择的那条模型路线可接收重算请求。缺工件时，仍可浏览存档。
    try:
        cfg=read(run/"plan.json") if run else dict(base_id=TRANSFER,base_sha256=SOURCES[TRANSFER][1])
        model=validate_base(cfg)
        require((BACKBONE/"config.json").is_file() and ((model/"tokenizer/tokenizer.json").is_file()
                or (BACKBONE/"tokenizer.json").is_file()), "LOCAL_TOKENIZER_OR_CONFIG_MISSING")
        payload=data(True,run)
        if run:
            require(payload["run"]["checkpoints"] and payload["run"]["samples"], "NO_LOCAL_CHECKPOINT")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("仅浏览历史记录，本地版本或输入核对未通过",type(exc).__name__,flush=True)
        payload=data(False,None)
        run=None
    allowed_history={r["sample_id"] for r in payload["traces"]} if payload["serving"] and not run else set()
    allowed_validation={r["id"] for r in payload["run"]["samples"]} if run else set()
    content=render(payload)
    lock=threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def header(self,mime,size,status=200,span=None):
            self.send_response(status)
            self.send_header("Content-Type",mime)
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            if span:
                self.send_header("Content-Range",span)
            self.send_header("Accept-Ranges","bytes")
            self.send_header("Content-Length",str(size))
            self.end_headers()
        def emit(self,body,mime="application/json",status=200):
            self.header(mime,len(body),status)
            self.wfile.write(body)
        def do_GET(self):
            if self.headers.get("Host")!=self.server.local:
                return self.send_error(403)
            key=unquote(urlsplit(self.path).path)
            if key==ROOT+"index.html":
                return self.emit(content,"text/html; charset=utf-8")
            file=BASE/key.lstrip("/")
            if file not in ALLOWED or file.resolve()!=file or not file.is_file():
                return self.send_error(404)
            size=file.stat().st_size
            lo,hi=0,size-1
            span=None
            if self.headers.get("Range"):
                match=re.fullmatch("bytes=([0-9]+)-([0-9]*)",self.headers["Range"])
                if not match:
                    return self.send_error(416)
                lo=int(match[1])
                if match[2]:
                    hi=min(hi,int(match[2]))
                if lo>hi:
                    return self.send_error(416)
                span=f"bytes {lo}-{hi}/{size}"
            mime=mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            self.header(mime,hi-lo+1,206 if span else 200,span)
            try:
                with file.open("rb") as src:
                    src.seek(lo)
                    while lo<=hi:
                        buf=src.read(min(hi-lo+1,1<<18))
                        if not buf:
                            break
                        self.wfile.write(buf)
                        lo+=len(buf)
            except (BrokenPipeError,ConnectionResetError):
                return
        def do_POST(self):
            if self.path!="/infer" or self.headers.get("Host")!=self.server.local or self.headers.get("Origin")!=(
                    "http://"+self.server.local) or self.headers.get("X-Replay")!="local" or not (
                    self.headers.get("Content-Length","").isdigit() and 0<int(self.headers["Content-Length"])<3000):
                return self.send_error(403)
            if not lock.acquire(blocking=False):
                return self.send_error(409)
            try:
                p=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                ident=p["sample"]
                step=p["step"]
                require((step is None and ident in allowed_history) or (run and type(step) is int and
                        step in payload["run"]["checkpoints"] and ident in allowed_validation),"SOURCE_NOT_ALLOWED")
                text=p["task"].strip()
                require(text and text.isprintable() and len(text)<=300,"TASK")
                from trace import replay_requested
                dest=PROJECT/"reports"/("replay-"+uuid.uuid4().hex[:12])
                replay_requested(ident,text,dest,run if step is not None else None,step)
                r=trace_item(dest/(ident+".json"),True)
                self.emit(json.dumps(r,allow_nan=False).encode())
            except (BrokenPipeError,ConnectionResetError):
                pass
            except Exception as e:
                self.emit(json.dumps({"error":type(e).__name__}).encode(),status=422)
            finally:
                lock.release()

    with ThreadingHTTPServer(("127.0.0.1",port),Handler) as server:
        server.local=f"127.0.0.1:{server.server_port}"
        print("http://"+server.local+ROOT+"index.html",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=["REPLAY"])
    parser.add_argument("--serve",action="store_true")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--run",type=Path)
    args=parser.parse_args()
    if args.mode and args.serve:
        serve(args.port,inside(args.run,TRAIN_RUNS) if args.run else None)
    elif not args.mode and not args.serve and not args.run:
        dst=inside(OUT/"index.html",OUT)
        tmp=dst.with_suffix("."+uuid.uuid4().hex[:8]+".tmp")
        tmp.write_bytes(render(data()))
        tmp.replace(dst)
        print(dst)
    else:
        parser.error("默认静态浏览，重新推理必须另行获得 REPLAY 授权并使用 --serve。")


if __name__=="__main__":
    main()
