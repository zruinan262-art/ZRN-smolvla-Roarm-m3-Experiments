"""001.2 离线测试追加式接口。只向独立合成文件写入事件，不发送任何硬件数据。"""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import threading
import time
import uuid

from capture import Recorder, feed, save_line
from common import PROJECT,OUT,NS,read,write,records,jpeg,LOCK
from protocol import SYN, STREAMS, STAGES, require

SOURCE=PROJECT/"raw"/SYN/"check20-v1/test-check20-v1-0"


def wait_for(test,deadline=2.0):
    start=time.monotonic()
    while not test():
        if time.monotonic()-start>deadline:
            raise RuntimeError("事件接入超时")
        time.sleep(.005)


def shift(row,delta):
    value=deepcopy(row)
    for key in value:
        if key.endswith("_ns") and isinstance(value[key],int):
            value[key]+=delta
    if "camera" in value:
        value["camera"]["monotonic_ns"]+=delta
    return value


def main():
    rid="append-"+uuid.uuid4().hex[:10]
    meta=read(SOURCE/"session.json")
    require(meta["kind"]==SYN,"FIXTURE_ONLY")
    streams={k:records(SOURCE/(k+".jsonl")) for k in STREAMS}
    folder=PROJECT/"raw"/SYN/rid/"input"
    folder.mkdir(parents=True)
    delta=time.monotonic_ns()-NS-250_000_000
    for src,anchors in meta["anchors"].items():
        meta["anchors"][src]=[[t+delta for t in anchor] for anchor in anchors]
    rec=Recorder(meta,SYN,rid)
    rec.ready=False
    previews=[]
    try:
        with (folder/"events.jsonl").open("x") as log,(folder/"frames.mjpg").open("xb") as video,(
                SOURCE/"frames.mjpg").open("rb") as src:
            worker=threading.Thread(target=feed,args=(rec,folder,False),daemon=True)
            worker.start()
            require(rec.source_attached.wait(2),"SUBSCRIBER_NOT_READY")
            # 开始前的心跳只用于探测与预热，不进入回合。边界过后按 20 Hz 逐条追加。
            for i in range(7):
                for name in ("frames","states","targets"):
                    p=shift(streams[name][i],time.monotonic_ns()-2*NS-i*NS//20-10_000_000)
                    save_line(log,{"name":name,"value":p})
                time.sleep(.05)
            wait_for(lambda:rec.ready)
            rec.begin()
            boundary=shift(streams["targets"][0],time.monotonic_ns()-2*NS-10_000_000)
            save_line(log,{"name":"targets","value":boundary})
            wait_for(lambda:not rec.arm_at_boundary)
            for i,frame in enumerate(streams["frames"]):
                t=(2*NS+delta+i*NS//20+10_000_000)/NS
                time.sleep(max(0,t-time.monotonic()))
                buf=jpeg(src,frame)
                require(video.tell()==frame["offset"],"INDEX")
                video.write(buf)
                video.flush()
                for name in ("intent","frames","states","targets"):
                    evt={"name":name,"value":shift(streams[name][i],delta)}
                    msg=json.dumps(evt,allow_nan=False)
                    if i in (6,31,73) and name=="targets":
                        log.write(msg[:29])
                        log.flush()
                        time.sleep(.008)
                        log.write(msg[29:]+"\n")
                    else:
                        log.write(msg+"\n")
                log.flush()
                rec.watchdog()
                if i%20==10:
                    previews.append(rec.snapshot()["can_demonstrate"])
                require(rec.status==1,"UNEXPECTED_SEAL_"+rec.warning)
            wait_for(lambda:rec.count["targets"]==120)
            rec.freeze()
            worker.join(timeout=1)
            require(not worker.is_alive() and rec.status==5 and any(previews),"FREEZE_FAILED")
            for name,k in meta["markers"].items():
                if name in STAGES[1:-1]:
                    require(rec.inspect_frame(k)==jpeg(src,streams["frames"][k]),"WRONG_REVIEW_IMAGE")
                    rec.note(name,k)
            rec.stop("SUCCESS",visually_checked=True)
            rec.worker.join(timeout=30)
            result=rec.snapshot()
            require(result["result"]["passed"] and all(x["n"]==120 and x["gaps"]==0 for x in result["streams"].values())
                    and result["result"]["unconfirmed"]==120,"APPEND_QUALITY")
            write(OUT/SYN/(rid+".json"),dict(source=SYN,mode="APPEND_FILE_TEST",fragmented_packets=[6,31,73],ready_windows=previews,
                result=result,passed=True,**LOCK))
            print(rid,previews,result["streams"])
    finally:
        if rec.status in (1,2,5):
            rec.stop("FAULT","TEST_INTERRUPTED")


if __name__=="__main__":
    main()
