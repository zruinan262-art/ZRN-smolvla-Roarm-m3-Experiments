"""001.2 单回合记录器。仅从本地追加日志接收已发生的事件，永远不转发或发送设备指令。"""
from __future__ import annotations
import argparse
import errno
import re
from collections import deque
from bisect import bisect_right
from datetime import datetime, timezone
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from queue import Queue, Full
import shutil
import signal
import threading
import time
import uuid

import cv2
import numpy as np

from common import PROJECT, OUT, LOCK, NAMES, TASK, NS, read, write, inside, sha, digest, jpeg, records
from intake import seal_raw, review, safe_id, report_dir
from protocol import CFG, Clock, TX, STAGES, STREAMS, SYN, REAL, processor, require, Reject

STATUS = ["待开始","REC","暂停","保存中","已复读验收","已停录待补标"]
REASONS = {"drop":"球掉落","miss":"未抓住","wrong":"错误目标","intervention":"人工干预",
           "stream":"记录中断","other":"其他失败","discard":"废弃标记"}
FIELDS={
    "frames":{"seq","kind","host_rx_ns","camera","sha256","offset","length"},
    "states":{"seq","kind","controller_ns","received_monotonic_ns","positions_rad","overcurrent",
              "overtemperature","voltage_alarm","fresh_axes"},
    "intent":{"seq","kind","phone_ns","event","axis","direction"},
    "targets":{"seq","kind","source","decision_ns","sent_ns","host_rx_ns","intent_seq","ids","bounded_seq",
               "bounded_counts","sent_counts","write_complete","ack","ack_ns","ack_seq"}}
META_FIELDS=("session","family","lighting","ball_position","camera_settings","fps","anchors","calibration")


def check_anchors(anchors):
    from protocol import SOURCES, Clock
    require(isinstance(anchors,dict) and set(anchors)==set(SOURCES),"CLOCK_ANCHORS")
    for k in SOURCES:
        Clock.fit(anchors[k])
    return anchors


def control_profile(profile):
    """只保留相机和试录的有限配置。禁止把原厂网络响应、连接凭据或 URL 作为元数据写入。"""
    require(profile["kind"]==REAL and profile["safety_reviewed"] is True and profile["source"]==TX
            and profile["single_manual_operator"] is True and profile["fps"] in CFG["fps_options"],"CAPTURE_BLOCKED")
    for key in ("session","family","lighting","ball_position"):
        safe_id(profile[key])
    cam=profile["camera_settings"]
    require(set(cam)<= {"resolution","fps","exposure","gain","white_balance","format","focus"} and
            cam["resolution"]==CFG["resolution"] and cam["format"]=="MJPEG" and
            all(type(v) in (int,float) and np.isfinite(v) for k,v in cam.items() if k not in ("resolution","format"))
            and cam["fps"]>=profile["fps"],"CAMERA_SETTINGS")
    proof=profile["calibration"]
    fields={"verified_tx_semantics","six_axes_verified","clock_verified","rate_frozen","onsite_reviewed"}
    require(set(proof)==fields|{"profile_sha256"} and proof["profile_sha256"]==processor()["profile_sha256"] and
            all(proof[k] is True for k in fields),"FIELD_CALIBRATION_PENDING")
    if "anchors" in profile:
        check_anchors(profile["anchors"])
    return {k:profile[k] for k in (*META_FIELDS,"kind") if k in profile}


def now_utc():
    return datetime.now(timezone.utc).isoformat()


def save_line(fp,obj):
    fp.write(json.dumps(obj,allow_nan=False,separators=(",",":"))+"\n")
    fp.flush()


def packet_data(name,row,kind):
    """拒绝任意原始网络内容，只留协议白名单字段。"""
    require(name in FIELDS and row["kind"]==kind and set(row)<=FIELDS[name],"BAD_STREAM_FIELDS")
    if name=="frames":
        require(set(row["camera"])<={"stream_id","monotonic_ns","sample_sequence","wall_ns","sequence"},"BAD_CAMERA_FIELDS")
        safe_id(row["camera"]["stream_id"])
        require(type(row["offset"]) is int and row["offset"]>=0 and type(row["length"]) is int and
                0<row["length"]<=16*1024*1024,"JPEG_INDEX")
        require(all(type(v) is int for k,v in row["camera"].items() if k!="stream_id"),"BAD_CAMERA_FIELDS")
    for k,v in row.items():
        if k=="camera":
            continue
        require(not isinstance(v,dict) and (not isinstance(v,list) or
                all(type(x) in (int,float,bool) for x in v)), "BAD_PAYLOAD")
        if type(v) is str:
            require(v in (SYN,REAL,TX,"CONFIRMED","UNCONFIRMED","down","up","hold") or
                    (k=="sha256" and len(v)==64 and set(v)<=set("0123456789abcdef")), "BAD_STRING")
    return dict(row)


def card(folder, result):
    """封存后仅展示本次实录的若干关键帧。失败回合也能回看，未留图的地方明确标缺。"""
    meta=read(folder/"session.json")
    key=folder.name
    target=report_dir(folder)/"review"/key
    target.mkdir(parents=True,exist_ok=True)
    frames=records(folder/"frames.jsonl")
    labels=[]
    if frames:
        indexes={0,len(frames)//2,len(frames)-1}
        targets=records(folder/"targets.jsonl")
        for k in meta.get("markers",{}).values():
            if k<len(targets):
                indexes.add(min(range(len(frames)),key=lambda j:abs(frames[j]["host_rx_ns"]-targets[k]["host_rx_ns"])))
        with (folder/"frames.mjpg").open("rb") as src:
            for i in sorted(indexes):
                try:
                    data=jpeg(src,frames[i])
                except ValueError:
                    continue
                image=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_REDUCED_COLOR_4)
                if image is not None:
                    cv2.imwrite(str(target/f"{i}.jpg"),image)
                    labels.append(f'<figure><img src="{i}.jpg" width="400" alt="实录帧"><figcaption>记录索引 {i}</figcaption></figure>')
    text=f"{meta['kind']}　{meta['outcome']}　"+("质检通过" if result["passed"] else "拒收 · "+result["reason"])
    body='<!doctype html><html lang="zh"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>单回合复核</title><style>body{font:16px system-ui;color:#153447;padding:4%}main{display:flex;flex-wrap:wrap}figure{margin:1rem 1rem 1rem 0}img{width:min(400px,90vw)}</style>'
    body+="<h1>"+html.escape(key)+"</h1><p>"+html.escape(text)+"</p><p>仅作人工回看。原图与下发数据分别核对。控制通道锁定。</p><main>"
    body+="".join(labels) or "<p>无可用画面</p>"
    (target/"index.html").write_text(body+"</main></html>",encoding="utf-8")
    return target/"index.html"


class Recorder:
    def __init__(self,profile,kind,run):
        self.lock=threading.RLock()
        self.kind=kind
        self.run=safe_id(run)
        key="ep-"+uuid.uuid4().hex[:16]
        self.path=inside(PROJECT/"raw"/kind/self.run/key,PROJECT/"raw")
        self.meta={k:profile[k] for k in META_FIELDS if k in profile}
        self.meta.update(schema="m3s.capture.v1",episode=key,kind=kind,run_id=run,task=TASK,
            basket="physical_left",camera="CAM-001",robot="RoArm-M3-S",processor=processor(),order=NAMES,
            state_domain="wire_rad",clock="WSL_HOST_MONOTONIC",action_source=TX,status="OPEN",
            markers={"start":0},interruptions=[],interventions=[],review={},outcome="UNKNOWN",failure="",**LOCK)
        self.status=0
        self.warning=""
        self.ready=kind==SYN
        self.arm_at_boundary=False
        self.source_attached=threading.Event()
        self.file_handles={}
        self.result=None
        self.last_good_ack=None
        self.preview=None
        self.started=None
        self.recent={k:deque(maxlen=60) for k in STREAMS}
        self.last={k:None for k in STREAMS}
        self.count={k:0 for k in STREAMS}
        self.missed={k:0 for k in STREAMS}
        self.shadow=Queue(maxsize=1)
        self.shadow_drops=0
        self.finish_time=None
        self.marks=[]
        self.review_at_eof=False
        self.inspect_rows=[]

    def health(self,now=None):
        now=time.monotonic() if now is None else now
        rows={}
        for name,q in self.recent.items():
            window=[x for x in q if x>now-3]
            hz=(len(window)-1)/(window[-1]-window[0]) if len(window)>1 and window[-1]>window[0] else 0
            rows[name]=dict(hz=round(hz,1),age_ms=round(1000*(now-q[-1])) if q else None,
                            gaps=self.missed[name],n=self.count[name])
        return rows

    def begin(self):
        with self.lock:
            require(self.status==0 and self.ready and (self.kind==SYN or self.source_attached.is_set()),"NOT_READY")
            require(shutil.disk_usage(PROJECT).free>=CFG["minimum_free_bytes"],"LOW_DISK")
            self.path.mkdir(parents=True)
            self.started=time.monotonic()
            self.meta["utc"]=now_utc()
            write(self.path/"session.json",self.meta)
            self.image=(self.path/"frames.mjpg").open("xb")
            self.file_handles={k:(self.path/(k+".jsonl")).open("x") for k in [*STREAMS,"marks"]}
            self.arm_at_boundary=self.source_attached.is_set()
            self.status=1
            self.note("start")

    def note(self,action,index=None):
        with self.lock:
            require(self.status in (1,2,5),"NOT_RECORDING")
            if self.status==5 and action!="end":
                require(action in STAGES[1:-1] or action in ("wait_begin","wait_end"),"ONLY_REVIEW")
                require(index is not None and type(index) is int and 0<=index<len(self.inspect_rows)
                        and self.inspect_rows[index] is not None,"NO_SUCH_OBSERVATION")
            allowed={"pause","continue","start","end","wait_begin","wait_end","discard",*STAGES}
            require(action in allowed,"UNKNOWN_MARK")
            require(action not in STAGES[1:-1] or self.count["targets"]>0,"NO_SUCH_OBSERVATION")
            require(action!="pause" or self.status==1,"ALREADY_PAUSED")
            require(action!="continue" or self.status==2,"NOT_PAUSED")
            idx=max(0,self.count["targets"]-1)
            user_idx=idx if index is None else index
            require(type(user_idx) is int and 0<=user_idx<=idx,"NO_SUCH_OBSERVATION")
            mark={"event":action,"host_ns":time.monotonic_ns(),"k":user_idx,"supplement":index is not None}
            self.marks.append(mark)
            save_line(self.file_handles["marks"],mark)
            if action in STAGES:
                self.meta["markers"][action]=user_idx
            if action=="pause":
                self.status=2
                self.meta["interruptions"].append("OPERATOR_PAUSE")
            if action=="continue":
                self.status=1

    def add(self,name,value,buf=None,now=None):
        with self.lock:
            if self.status not in (1,2):
                return
            row=packet_data(name,value,self.kind)
            t=time.monotonic() if now is None else now
            if self.last[name] is not None and row["seq"]!=self.last[name]+1:
                self.missed[name]+=max(1,row["seq"]-self.last[name]-1)
                self.warning="事件序号跳变"
                self.meta["interruptions"].append("SEQUENCE_GAP")
            self.last[name]=row["seq"]
            self.recent[name].append(t)
            if self.status==2:
                if name=="states" and (row["overcurrent"] or row["overtemperature"] or row["voltage_alarm"]
                                       or row["fresh_axes"]!=[True]*6):
                    self.stop("FAULT","ALARM_OR_STALE_AXIS")
                return
            if name=="frames":
                require(buf and len(buf)==row["length"] and digest(buf)==row["sha256"],"IMAGE_CORRUPTION")
                row["offset"]=self.image.tell()
                self.image.write(buf)
                self.image.flush()
                self.preview=buf
                # 旁观进程只能获取已落盘的索引。满队列直接丢旁观任务，保留原始记录。
                try:
                    self.shadow.put_nowait((self.path,row["seq"],row["offset"],row["length"]))
                except Full:
                    self.shadow_drops+=1
            if name=="states" and "initial_wire_rad" not in self.meta:
                self.meta["initial_wire_rad"]=row["positions_rad"]
            save_line(self.file_handles[name],row)
            self.count[name]+=1
            if name=="states" and (row["overcurrent"] or row["overtemperature"] or row["voltage_alarm"]
                                   or row["fresh_axes"]!=[True]*6):
                self.stop("FAULT","ALARM_OR_STALE_AXIS")
            if name=="targets":
                from protocol import decode_tx
                try:
                    decode_tx(row)
                    self.last_good_ack=row["ack"]
                except (ValueError,KeyError,TypeError):
                    self.stop("FAULT","ACTION_LABEL_UNAVAILABLE")
                    return
            if self.missed[name] and self.status in (1,2):
                self.stop("FAULT","SEQUENCE_GAP_"+name)

    def watchdog(self,now=None,free=None):
        with self.lock:
            return self.check_stream(now,free)

    def check_stream(self,now,free):
        if self.status not in (1,2):
            return
        now=time.monotonic() if now is None else now
        free=shutil.disk_usage(PROJECT).free if free is None else free
        if free<CFG["minimum_free_bytes"]:
            self.stop("FAULT","LOW_DISK")
            return
        for channel in ("frames","states","targets"):
            q=self.recent[channel]
            if now-(q[-1] if q else self.started)>CFG["loss_of_stream_seconds"]:
                self.stop("FAULT","TIMEOUT_"+channel)
                return

    def refresh_anchors(self):
        if self.kind==REAL:
            anchor_path=inside(self.inbox/"anchors.json",self.inbox)
            if anchor_path.is_file():
                self.meta["anchors"]=check_anchors(read(anchor_path))

    def freeze(self):
        """只停止本回合落盘。人手操作结束后可用原始图像补标，不把复核等待录成动作。"""
        with self.lock:
            require(self.status==1 and self.count["targets"]>0,"NOT_RECORDING")
            self.status=5
            self.finish_time=time.monotonic()
            self.meta["ended_utc"]=now_utc()
            self.meta["status"]="REVIEW"
            try:
                self.refresh_anchors()
                clock=Clock.fit(self.meta["anchors"]["controller"])
                frames=records(self.path/"frames.jsonl")
                arrivals=[f["host_rx_ns"] for f in frames]
                require(all(b>a for a,b in zip(arrivals,arrivals[1:])),"IMAGE_GAP_OR_ORDER")
                for tx in records(self.path/"targets.jsonl"):
                    decision=clock.map(tx["decision_ns"])
                    i=bisect_right(arrivals,decision-clock.bound_ns)-1
                    self.inspect_rows.append(frames[i] if i>=0 and decision-arrivals[i]<=NS/self.meta["fps"] else None)
                write(self.path/"session.json",self.meta)
            except (KeyError,ValueError,TypeError,OSError) as exc:
                self.stop("FAULT",str(exc) if isinstance(exc,Reject) else "REVIEW_INPUT")
                return

    def inspect_frame(self,k):
        with self.lock:
            require(self.status==5 and 0<=k<len(self.inspect_rows) and self.inspect_rows[k] is not None,
                    "NO_SUCH_OBSERVATION")
            with (self.path/"frames.mjpg").open("rb") as f:
                return jpeg(f,self.inspect_rows[k])

    def stop(self,outcome,reason="",visually_checked=False):
        with self.lock:
            require(self.status in (1,2,5),"ALREADY_CLOSED")
            require(outcome in ("SUCCESS","FAILED","DISCARD","FAULT"),"UNKNOWN_OUTCOME")
            self.note("end")
            self.status=3
            self.finish_time=self.finish_time or time.monotonic()
            self.warning=REASONS.get(reason,reason)
            if reason=="intervention":
                self.meta["interventions"].append("OPERATOR_REPORTED")
            self.meta.update(outcome=outcome,failure=reason,ended_utc=self.meta.get("ended_utc",now_utc()),
                sealed_utc=now_utc(),shadow_drops=self.shadow_drops,
                review={k:visually_checked is True for k in ("target_visible","lift_confirmed","left_retained","clear")})
            if outcome=="FAULT":
                self.meta["interruptions"].append(reason)
            self.meta["status"]="CLOSED" if not self.meta["interruptions"] else "PARTIAL"
            for f in [self.image,*self.file_handles.values()]:
                f.flush()
                os.fsync(f.fileno())
                f.close()
            write(self.path/"session.json",self.meta)
        # 异步封存，界面仍可显示“保存中”。任何异常都不进入转换。
        def process():
            try:
                seal_raw(self.path)
                info=review(self.path)
                info["review"]=str(card(self.path,info))
            except Exception as err:
                info={"passed":False,"reason":"READBACK_"+type(err).__name__}
                try:
                    write(report_dir(self.path)/"quarantine"/(self.path.name+".json"),dict(info,raw=str(self.path)))
                except OSError:
                    info["detail"]="写盘失败，保留未提交原件。请检查空间后执行中断复核。"
            with self.lock:
                self.result=info
                self.status=4
        self.worker=threading.Thread(target=process,daemon=False)
        self.worker.start()

    def snapshot(self):
        with self.lock:
            now=self.finish_time or time.monotonic()
            health=self.health(now)
            ready=self.status==1 and all(health[k]["n"]>=3 and health[k]["gaps"]==0 and
                health[k]["hz"]>=self.meta["fps"]*.8 and health[k]["age_ms"] is not None and
                health[k]["age_ms"]<=200 for k in ("frames","states","targets")) and not self.meta["interruptions"]
            missing=[name for name in STAGES[1:-1] if name not in self.meta["markers"]]
            return dict(status=STATUS[self.status],kind=self.kind,key=self.path.name,streams=health,missing=missing,
                free_gib=round(shutil.disk_usage(PROJECT).free/(1024**3),2),seconds=round(now-self.started,1) if self.started else 0,
                warning=self.warning,ready=self.ready,can_demonstrate=ready,marks=self.marks[-12:],
                result=self.result,target_status="合成目标，未发送设备指令" if self.kind==SYN else {"CONFIRMED":"末条已发送，有匹配回执","UNCONFIRMED":"末条已发送，未确认"}.get(self.last_good_ack,"ACTION_LABEL_UNAVAILABLE"),
                shadow_skipped=self.shadow_drops,**LOCK)


def recover(path):
    """中断恢复只封存证据。绝不续写旧 episode 或重连设备。"""
    folder=inside(path,PROJECT/"raw")
    require(not (folder/"COMMITTED.json").exists(),"ALREADY_SEALED")
    meta=read(folder/"session.json")
    require(meta["status"] in ("OPEN","PARTIAL","CLOSED","REVIEW"),"CLOSED_SESSION")
    # 只为缺提交标记的中断样本另建快照。保留原始未写完的行，永不在原目录补写提交标记。
    names=["session.json","frames.mjpg","marks.jsonl"]+[k+".jsonl" for k in STREAMS]
    hashes={k:sha(inside(folder/k,folder)) for k in names if (folder/k).is_file()}
    info=review(folder)
    require(not info["passed"],"INTERRUPTED_SESSION_ACCEPTED")
    write(report_dir(folder)/"recovery"/(safe_id(folder.name)+"-"+uuid.uuid4().hex[:8]+".json"),
        dict(**info,partial_hashes=hashes,missing=sorted(set(names)-set(hashes)),resumed=False))
    return info


def read_appended(fd,offset):
    """F 盘 9p 在文件末尾偶尔给出 ENODATA。仅对该错误等待新字节，绝不改变偏移或复用旧样本。"""
    try:
        return os.pread(fd,65536,offset)
    except OSError as err:
        if err.errno!=errno.ENODATA:
            raise
        return b""


def feed(rec,source,fixture):
    """读取已授权上游单向落地的事件。此进程没有任何串口、采集卡、板端或手机接口。"""
    try:
        if fixture:
            streams={k:records(source/(k+".jsonl")) for k in STREAMS}
            with (source/"frames.mjpg").open("rb") as src:
                for i,f in enumerate(streams["frames"]):
                    while rec.status==0:
                        time.sleep(.03)
                    if rec.status>=3:
                        return
                    deadline=rec.started+i/rec.meta["fps"]
                    time.sleep(max(0,deadline-time.monotonic()))
                    for name in STREAMS:
                        rec.add(name,streams[name][i],jpeg(src,f) if name=="frames" else None)
                # 仅合成测试文件有 EOF。真实记录没有按时长自动结束的分支。
                if rec.status==1 and rec.review_at_eof:
                    rec.freeze()
                    return
                if rec.status==1:
                    rec.meta["markers"]=read(source/"session.json")["markers"]
                    rec.stop("SUCCESS",visually_checked=True)
            return
        # 使用二进制字节偏移读取追加流。分片落盘的半行先保留，收到换行后才解析。
        with (source/"events.jsonl").open("rb") as log,(source/"frames.mjpg").open("rb") as src:
            position=log.seek(0,2)
            skip_partial=bool(position and os.pread(log.fileno(),1,position-1)!=b"\n")
            pending=b""
            rec.source_attached.set()
            last={k:deque(maxlen=10) for k in STREAMS}
            while rec.status<3:
                if b"\n" not in pending:
                    chunk=read_appended(log.fileno(),position)
                    position+=len(chunk)
                    pending+=chunk
                line,sep,rest=pending.partition(b"\n")
                require(len(line)<=8192,"EVENT_TOO_LARGE")
                if not sep:
                    if rec.status==0:
                        rec.ready=all(len(last[k])>4 and time.monotonic()-last[k][-1]<.2 and
                            .6*rec.meta["fps"] <= (len(last[k])-1)/max(1e-9,last[k][-1]-last[k][0]) <= 3*rec.meta["fps"]
                            for k in ("frames","states","targets"))
                    time.sleep(.005)
                    continue
                pending=rest
                if skip_partial:
                    skip_partial=False
                    continue
                event=json.loads(line)
                require(set(event)=={"name","value"},"BAD_EVENT")
                name=event["name"]
                value=packet_data(name,event["value"],rec.kind)
                arrival=time.monotonic()
                last[name].append(arrival)
                if name!="intent":
                    ts="received_monotonic_ns" if name=="states" else "host_rx_ns"
                    require(0<=time.monotonic_ns()-value[ts]<=int(CFG["loss_of_stream_seconds"]*NS),"SOURCE_STALE")
                if rec.status==0:
                    if name=="targets":
                        from protocol import decode_tx
                        decode_tx(value)
                    elif name=="states":
                        require(value["fresh_axes"]==[True]*6 and not any(value[k] for k in
                            ("voltage_alarm","overtemperature","overcurrent")),"ALARM_OR_STALE_AXIS")
                    continue
                if rec.arm_at_boundary:
                    # 不从周期中段开始，先等一个已发生的下发边界。此时仍未提示操作者可以开始。
                    if name=="targets":
                        rec.arm_at_boundary=False
                    continue
                rec.add(name,value,jpeg(src,value) if name=="frames" else None)
    except Exception as error:
        if rec.kind==SYN:
            import traceback
            traceback.print_exc()
        rec.warning=str(error) if isinstance(error,Reject) else "INPUT_"+type(error).__name__+str(getattr(error,'errno',''))
        rec.ready=False
        with rec.lock:
            if rec.status in (1,2):
                rec.stop("FAULT",rec.warning)


def server(rec,port):
    class Handler(BaseHTTPRequestHandler):
        protocol_version="HTTP/1.1"
        def log_message(self,*args):
            pass
        def send_data(self,body,ctype,code=200):
            self.send_response(code)
            self.send_header("Content-Type",ctype)
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def do_GET(self):
            if self.headers.get("Host")!=self.server.local:
                return self.send_error(403)
            p=self.path.partition("?")[0]
            if p=="/":
                return self.send_data(Path(__file__).with_name("capture.html").read_bytes(),"text/html; charset=utf-8")
            if p=="/status":
                return self.send_data(json.dumps(rec.snapshot()).encode(),"application/json")
            if re.fullmatch("/observation/[0-9]{1,8}",p):
                try:
                    return self.send_data(rec.inspect_frame(int(p.split("/")[-1])),"image/jpeg")
                except (ValueError,OSError):
                    return self.send_error(404)
            if p=="/frame" and rec.preview:
                return self.send_data(rec.preview,"image/jpeg")
            if p.startswith("/review/") and rec.result and "review" in rec.result:
                name=p[len("/review/"):]
                if name=="index.html" or name.endswith(".jpg") and name[:-4].isdigit():
                    data=Path(rec.result["review"]).with_name(name).read_bytes()
                    return self.send_data(data,"image/jpeg" if name.endswith(".jpg") else "text/html; charset=utf-8")
            self.send_error(404)
        def do_POST(self):
            if (self.path!="/mark" or self.headers.get("Host")!=self.server.local or
                self.headers.get("Origin")!="http://"+self.server.local or self.headers.get("X-Recorder")!="local"
                or not 0<int(self.headers.get("Content-Length","0"))<512):
                return self.send_error(403)
            try:
                obj=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                event=obj["event"]
                if event=="begin":
                    rec.begin()
                elif event=="freeze":
                    rec.freeze()
                elif event=="success":
                    require(obj.get("checked") is True,"VISUAL_REVIEW")
                    if rec.kind==REAL and rec.status==1:
                        try:
                            rec.refresh_anchors()
                        except (TypeError,ValueError,KeyError,OSError):
                            rec.stop("FAULT","CLOCK_ANCHORS")
                            return self.send_data(b'{}',"application/json")
                    rec.stop("SUCCESS",visually_checked=True)
                elif event in ("failed","discard"):
                    reason="discard" if event=="discard" else obj.get("reason","other")
                    require(reason in REASONS,"UNKNOWN_REASON")
                    rec.stop("DISCARD" if event=="discard" else "FAILED",reason)
                else:
                    require(event not in ("start","end"),"UNKNOWN_MARK")
                    rec.note(event,obj.get("index"))
                self.send_data(b'{}',"application/json")
            except (KeyError,TypeError,OSError,ValueError) as err:
                self.send_data(json.dumps({"error":str(err) if isinstance(err,Reject) else "INVALID"}).encode(),"application/json",409)
    http=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    http.local=f"127.0.0.1:{http.server_port}"
    return http


def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--synthetic",type=Path,help="只接受 SYNTHETIC_TEST 已封存文件")
    g.add_argument("--inbox",type=Path,help="仅供未来 CAPTURE 授权后的单向事件源")
    g.add_argument("--recover",type=Path)
    p.add_argument("--port",type=int,default=8764)
    p.add_argument("--run-id",help="可选单次记录编号，禁止复用")
    p.add_argument("--review-fixture",action="store_true",help="仅合成文件的手动补标测试")
    p.add_argument("--mode",choices=[REAL])
    args=p.parse_args()
    if args.recover:
        print(recover(args.recover))
        return
    if args.synthetic:
        source=inside(args.synthetic,PROJECT/"raw"/SYN)
        profile=read(source/"session.json")
        require(profile["kind"]==SYN,"NOT_SYNTHETIC")
    else:
        require(args.mode==REAL,"CAPTURE_REQUIRES_SEPARATE_AUTHORIZATION")
        source=inside(args.inbox,PROJECT/"raw/inbox")
        profile=control_profile(read(inside(source/"profile.json",source)))
        for name in ("events.jsonl","frames.mjpg"):
            require(inside(source/name,source).is_file() and not (source/name).is_symlink(),"SOURCE_UNAVAILABLE")
    run=safe_id(args.run_id) if args.run_id else "record-"+uuid.uuid4().hex[:12]
    require(not (PROJECT/"raw"/profile["kind"]/run).exists() and not (PROJECT/"reports"/run).exists(),"RUN_EXISTS")
    rec=Recorder(profile,profile["kind"],run)
    rec.inbox=source
    require(not args.review_fixture or bool(args.synthetic),"FIXTURE_ONLY")
    rec.review_at_eof=args.review_fixture
    http=server(rec,args.port)
    http.timeout=.1
    threading.Thread(target=feed,args=(rec,source,bool(args.synthetic)),daemon=True).start()
    print("http://"+http.local,"本地记录器，无制动功能",flush=True)
    print("记录路径",rec.path,"验收路径",report_dir(rec.path),flush=True)
    signal.signal(signal.SIGTERM,lambda *args: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        while True:
            http.handle_request()
            rec.watchdog()
    except KeyboardInterrupt:
        if rec.status in (1,2,5):
            rec.stop("FAULT","INTERRUPTED")
    finally:
        http.server_close()
        if hasattr(rec,"worker"):
            rec.worker.join()


if __name__=="__main__":
    main()
