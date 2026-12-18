"""交互回合落盘。记录工作线程不持有控制锁，封存后逐文件复读。"""
from __future__ import annotations

from m2 import *
from queue import Queue, Full,Empty
from collections import defaultdict
import threading
import re
import math
import cv2
import numpy as np

LIVE=P/"raw"/K/"drag"
INDEX=P/"reports"/"drag"
CHANNELS=("operator","computed","approved","rejected","mock_writes","mock_receipts","virtual_feedback",
          "real_writes","real_ack","real_feedback","frames","events","clock")
RAW_NAMES=[k+".jsonl" for k in CHANNELS]+["frames.mjpg","episode.json"]


def check_session(folder):
    folder=inside(folder,LIVE)
    document=read(folder/"COMMITTED.json")
    check(set(document)==set(RAW_NAMES),"RAW_FILES")
    for k,d in document.items():
        check(not (folder/k).is_symlink() and sha(folder/k)==d,"RAW_INTEGRITY")
    meta=read(folder/"episode.json")
    check(all(meta[k]==v for k,v in FLAGS.items()) and meta["episode"]==folder.name,"DOMAIN")
    info={k:records(folder/(k+".jsonl")) for k in CHANNELS}
    check(all(not info[c] for c in ("real_writes","real_ack","real_feedback")),"REAL_DATA_FORBIDDEN")
    for name,rows in info.items():
        check(all(x["kind"]==K and x["episode"]==meta["episode"] and x["log_index"]==i for i,x in enumerate(rows)),
              "STREAM_ORDER_"+name)
    if meta.get("mode")=="DRAG_OBSERVE_ONLY":
        check(all(not info[c] for c in ("operator","computed","approved","rejected","mock_writes","mock_receipts")),
              "DRAG_FORBIDS_ACTIONS")
        check(meta["action_label"]=="ACTION_LABEL_UNAVAILABLE" and meta["eligible"] is False,"DRAG_LABEL")
    inputs={x["seq"]:x for x in info["operator"] if x.get("accepted") and x.get("role")=="handset"}
    checks={x["decision"]:x for x in info["approved"]}
    proposals={x["decision"]:x for x in info["computed"]}
    check(len(proposals)==len(info["computed"]) and len(checks)==len(info["approved"]),"REPEAT_DECISION")
    images={r["capture"]:r for r in info["frames"]}
    readings={r["read"]:r for r in info["virtual_feedback"]}
    check(len(images)==len(info["frames"]) and len(readings)==len(info["virtual_feedback"]),"REPEATED_SAMPLE")
    for k,rows in [("frames",info["frames"]),("virtual_feedback",info["virtual_feedback"])]:
        check(all(b["sample_ns"]>a["sample_ns"] for a,b in zip(rows,rows[1:])), "NONINCREASING_"+k)
    for i,(tx,ack) in enumerate(zip(info["mock_writes"],info["mock_receipts"],strict=True)):
        review=checks[tx["decision"]]
        source=proposals[tx["decision"]]
        cmd=inputs[source["intent"]]
        frame=images[source["image"]]
        observed=readings[source["feedback"]]
        check(tx["seq"]==ack["seq"]==i and tx["real_tx"] is None and ack["real_ack"] is None
              and tx["transport"]=="MEMORY_ONLY" and review["verdict"]=="MOCK_ONLY"
              and review["moveit"]=="SAMPLED_CLEAR_DIAGNOSTIC" and review["clipped"] is False
              and tx["sent_counts"]==review["counts"]==source["counts"] and
              tx["mock_target_rad"]==review["canonical_rad"]==source["canonical_rad"],"UNPROVEN_WRITE")
        check(cmd["op"] in ("down","hold") and cmd["received_ns"]<=source["decision_ns"]
              and max(frame["ready_ns"],observed["sample_ns"])<=source["decision_ns"]<=review["checked_ns"]
              <=tx["mock_write_ns"] and tx["mock_write_ns"]-cmd["received_ns"]<=meta["command_lease_ns"]
              and ack["mock_ack"]=="UNCONFIRMED" and ack["mock_ack_ns"] is None,"STALE_OR_FAKE_ACK")
        check(not any(e["event"] in ("UP","STOP","END","FAULT") and
                  cmd["received_ns"]<=e["host_ns"]<=tx["mock_write_ns"] for e in info["events"]),
              "WRITE_AFTER_RELEASE")
    length=0
    with (folder/"frames.mjpg").open("rb") as video:
        for r in info["frames"]:
            check(r["offset"]==length and r["length"]>0,"IMAGE_OFFSET")
            b=jpeg(video,r)
            im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_REDUCED_GRAYSCALE_4)
            check(im is not None and im.std()>3,"VIRTUAL_IMAGE")
            length+=r["length"]
        check(not video.read(1),"TRAILING_IMAGE")
    return dict(**FLAGS,episode=folder.name,readback=True,counts={k:len(v) for k,v in info.items()},
                outcome=meta["outcome"],reason=meta["reason"],eligible=False,manual_annotation_only=True,
                relative_path=str(folder.relative_to(P)),manifest_sha256=sha(folder/"COMMITTED.json"))


class LogWriter:
    """每个回合单独队列。队列溢出、磁盘错误或复读失败都不允许标为成功。"""
    def __init__(self,meta,capacity=240):
        self.path=subpath(LIVE,meta["episode"])
        self.meta=meta.copy()
        self.started=meta.copy()
        self.q=Queue(maxsize=capacity)
        self.closing=threading.Event()
        self.error=""
        self.result=None
        self.thread=threading.Thread(target=self._work,name="mock-journal")
        self.thread.start()

    def log(self,channel,data,buf=None):
        if self.closing.is_set() or self.error:
            return False
        try:
            self.q.put_nowait((channel,data.copy(),buf))
            return True
        except Full:
            self.error="LOG_BACKPRESSURE"
            return False

    def finish(self,outcome,reason,at_ns):
        if not self.closing.is_set():
            self.meta.update(outcome=outcome,reason=reason,end_ns=at_ns,ended_utc=utc())
            self.closing.set()

    def _work(self):
        files={}
        try:
            guard_free()
            self.path.mkdir(parents=True,exist_ok=False)
            fresh(self.path/"started.json",self.started)
            files["video"]=(self.path/"frames.mjpg").open("xb")
            for key in CHANNELS:
                files[key]=(self.path/(key+".jsonl")).open("x",encoding="utf-8")
            counts=defaultdict(int)
            last=time.monotonic()
            while True:
                try:
                    name,row,buf=self.q.get(timeout=.05)
                except Empty:
                    if self.closing.is_set() and self.q.empty():
                        break
                    continue
                if buf is not None:
                    check(name=="frames","BAD_IMAGE_CHANNEL")
                    source=files["video"]
                    row.update(sha256=digest(buf),offset=source.tell(),length=len(buf))
                    source.write(buf)
                row.update(kind=K,episode=self.path.name,log_index=counts[name])
                append(files[name],row)
                counts[name]+=1
                if time.monotonic()-last>.45:
                    guard_free()
                    for f in files.values():
                        f.flush()
                    last=time.monotonic()
            for f in files.values():
                f.flush()
                os.fsync(f.fileno())
                f.close()
            if self.error:
                self.meta.update(outcome="FAULT",reason=self.error)
            fresh(self.path/"episode.json",self.meta)
            fresh(self.path/"COMMITTED.json",{k:sha(self.path/k) for k in RAW_NAMES})
            result=check_session(self.path)
            fresh(INDEX/(self.path.name+".json"),result)
            self.result=result
        except BaseException as exc:
            self.error=str(exc)[:90] if isinstance(exc,ValueError) else type(exc).__name__
            try:
                fresh(INDEX/(self.path.name+".incomplete.json"),dict(**FLAGS,episode=self.path.name,
                        readback=False,reason=self.error,outcome="FAULT",eligible=False))
            except OSError:
                pass
        finally:
            for f in files.values():
                if not f.closed:
                    f.close()


def recover(episode):
    folder=subpath(LIVE,episode)
    check(folder.is_dir(),"MISSING_EPISODE")
    if (folder/"COMMITTED.json").is_file():
        proof=check_session(folder)
    else:
        # 异常退出只登记只读快照。不得修改原始行尾或伪造写入成功。
        proof=dict(**FLAGS,episode=episode,readback=False,eligible=False,outcome="INTERRUPTED",
                   files={name:dict(size=(folder/name).stat().st_size,sha256=sha(folder/name))
                       for name in [*RAW_NAMES,"started.json"] if (folder/name).is_file() and not (folder/name).is_symlink()})
    dest=INDEX/"recovery"/(next_id(episode)+".json")
    fresh(dest,proof)
    print(dest,proof["outcome"],proof["readback"])
    return proof
