"""001.4 JSONL 转 TensorBoard。只读本地指标，不使用外部跟踪服务。"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler

from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
from tensorboard.compat.proto.event_pb2 import Event
from tensorboard.compat.proto.summary_pb2 import Summary
from tensorboard.summary.writer.event_file_writer import EventFileWriter

from common import PROJECT, OUT, RUN, LOCK, inside, read, write

TAGS={"loss":"train/loss","validation_mae":"validation/mae_rad","learning_rate":"train/lr",
      "gradient_norm":"train/grad_norm","vram_mib":"system/peak_allocated_mib",
      "samples_per_second":"system/samples_per_second","step_seconds":"system/seconds_per_step",
      "saved_step":"checkpoints/step","micro_step":"train/micro_step"}
TEST=PROJECT/"runs/SYNTHETIC_TEST"/RUN


def append_metrics(run, after=-1):
    root=inside(run,PROJECT/"runs")
    logdir=root/"tensorboard"
    kind="SYNTHETIC_TEST" if root.is_relative_to(PROJECT/"runs/SYNTHETIC_TEST") else "TRAIN_LOCAL"
    if not (root/"metrics.jsonl").exists():
        raise ValueError("没有本地指标文件，当前没有训练曲线")
    events=[]
    prev=-1
    with (root/"metrics.jsonl").open() as source:
        for line in source:
            if not line.endswith("\n"):
                break  # 正在追加的最后一行，下一轮复读。
            row=json.loads(line)
            step=row["step"]
            if row["kind"]!=kind or type(step) is not int or step<=prev:
                raise ValueError("来源或步数异常")
            prev=step
            if step<=after:
                continue
            pairs=[]
            for name,tag in TAGS.items():
                if name not in row:
                    continue
                value=row[name]
                if type(value) not in (int,float) or not math.isfinite(value):
                    raise ValueError(f"非有限指标 {name}")
                pairs.append(Summary.Value(tag=tag,simple_value=value))
            if not pairs:
                raise ValueError("空指标")
            events.append(Event(step=step,wall_time=row["wall_time"],summary=Summary(value=pairs)))
    if events:
        writer=EventFileWriter(str(logdir))
        try:
            for event in events:
                writer.add_event(event)
            writer.flush()
        finally:
            writer.close()
    return max(prev,after)


def last_step(run):
    folder=run/"tensorboard"
    if not folder.is_dir():
        return -1
    acc=EventAccumulator(str(folder),size_guidance={"scalars":0}).Reload()
    return max((i.step for tag in acc.Tags()["scalars"] for i in acc.Scalars(tag)),default=-1)


def serve(run,port,check=False):
    step=append_metrics(run,last_step(run))
    url=f"http://127.0.0.1:{port}"
    # 与既有 SW-EXT-SETUP-001 工具一致，只启动回环监听，前台 Ctrl+C 一并关闭。
    command=[str(Path(sys.executable).with_name("tensorboard")),"--host","127.0.0.1","--port",str(port),
             "--logdir",str(run/"tensorboard"),"--load_fast=false","--reload_interval=2"]
    with (run/"tensorboard-service.log").open("a") as logfile:
        proc=subprocess.Popen(command,stdout=logfile,stderr=subprocess.STDOUT)
        try:
            opener=build_opener(ProxyHandler({}))
            for _ in range(90):
                if proc.poll() is not None:
                    raise RuntimeError("TensorBoard 意外退出")
                try:
                    with opener.open(url+"/data/plugin/scalars/tags",timeout=2) as resp:
                        tags=json.load(resp)
                    if tags.get("."):
                        break
                except OSError:
                    pass
                time.sleep(.2)
            else:
                raise TimeoutError("TensorBoard 回读超时")
            print(url,flush=True)
            if check:
                counts={}
                for tag in TAGS.values():
                    req=url+"/data/plugin/scalars/scalars?"+urlencode({"run":".","tag":tag})
                    with opener.open(req,timeout=5) as resp:
                        values=json.load(resp)
                    counts[tag]=[v[1] for v in values]
                    if counts[tag]!=[0,10,20]:
                        raise ValueError("HTTP 回读失败 "+tag)
                return counts
            while proc.poll() is None:
                time.sleep(2)
                step=append_metrics(run,step)
        except KeyboardInterrupt:
            pass
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def check():
    TEST.mkdir(parents=True,exist_ok=True)
    data=TEST/"metrics.jsonl"
    if not data.exists():
        with data.open("x") as f:
            for n in [0,10,20]:
                row=dict(kind="SYNTHETIC_TEST",step=n,micro_step=n,loss=1/(1+n/10),validation_mae=.2/(1+n/20),
                         learning_rate=1e-5,gradient_norm=.15+n*.001,vram_mib=1024+n,step_seconds=.5+n/100,
                         samples_per_second=1/(.5+n/100),saved_step=n,wall_time=time.time())
                f.write(json.dumps(row)+"\n")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port=probe.getsockname()[1]
    counts=serve(TEST,port,True)
    if last_step(TEST)!=20 or append_metrics(TEST,20)!=20:
        raise ValueError("日志重复导入保护失败")
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1",port))==0:
            raise ValueError("服务未关闭")
    write(OUT/"tensorboard.json",dict(kind="SYNTHETIC_TEST",run=str(TEST),tags=counts,
          loopback_http_status=200,service_stopped=True,weight_updates=0,**LOCK))
    print("SYNTHETIC_TEST",len(counts),"tags",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check",action="store_true")
    group.add_argument("--serve",type=Path)
    group.add_argument("--import-log",type=Path)
    parser.add_argument("--port",type=int,default=6006)
    a=parser.parse_args()
    if a.check:
        check()
    else:
        r=inside(a.serve or a.import_log,PROJECT/"runs")
        if a.serve:
            serve(r,a.port)
        else:
            print(append_metrics(r,last_step(r)))
