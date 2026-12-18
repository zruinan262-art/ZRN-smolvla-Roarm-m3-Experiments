"""001.3 用 LeRobotDataset v3 原生写入器构建只追加、分区独立的数据版本。"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

import cv2
import numpy as np

from common import PROJECT, ID, OUT, FRONT, STATE, TASK, LOCK, NAMES, read, write, sha, inside, jpeg
from intake import inspect_episode, split_guard, safe_id
from protocol import SYN, REAL, CFG, require, Reject, processor, rgb


def emit(root, split, eps, kind):
    from lerobot.datasets.lerobot_dataset import LeRobotDataset, CODEBASE_VERSION
    from lerobot.configs import RGBEncoderConfig
    require(CODEBASE_VERSION=="v3.0","LEROBOT_VERSION")
    fps=eps[0]["meta"]["fps"]
    size=CFG["rgb_size"]
    features={FRONT:{"dtype":"video","shape":(size,size,3),"names":["height","width","channels"]},
              STATE:{"dtype":"float32","shape":(6,),"names":NAMES},
              "action":{"dtype":"float32","shape":(6,),"names":NAMES}}
    repo_id=f"local/m3s_redball_front_v1_{split}" if kind==REAL else f"local/synthetic_test_{split}"
    ds=LeRobotDataset.create(repo_id,fps,features,root=root,robot_type="roarm_m3_s",use_videos=True,
                             video_backend="pyav",rgb_encoder=RGBEncoderConfig(vcodec="h264",crf=14,g=6,preset="fast"),
                             encoder_threads=2,image_writer_threads=0,image_writer_processes=0)
    entries=[]
    try:
        for ep in eps:
            meta=ep["meta"]
            with (Path(ep["root"])/"frames.mjpg").open("rb") as source:
                for i,t in enumerate(ep["timeline"]):
                    image=rgb(jpeg(source,ep["frames"][t["image_index"]]))
                    ds.add_frame({FRONT:image,STATE:np.asarray(ep["state"][i],np.float32),
                                  "action":np.asarray(ep["action"][i],np.float32),"task":TASK})
            ds.save_episode(parallel_encoding=False)
            sidecar=root/"timing"/(meta["episode"]+".json")
            write(sidecar,dict(clock=ep["clock"],timeline=ep["timeline"]))
            entries.append(dict(episode=meta["episode"],session=meta["session"],family=meta["family"],
                markers=meta["markers"],frames=len(ep["timeline"]),source=ep["root"],
                committed_hash=ep["manifest_sha256"],timing_sha256=sha(sidecar)))
    finally:
        ds.finalize()
    write(root/"provenance.json",dict(id=ID,kind=kind,split=split,repo_id=repo_id,episodes=entries,
          format=CODEBASE_VERSION,processor=processor(),fps=fps,task=TASK,**LOCK))


def prepare(plan):
    require(plan["kind"] in (SYN,REAL) and plan["entries"],"EMPTY_PLAN")
    entries=[]
    for row in plan["entries"]:
        path=inside(row["path"],PROJECT/"raw"/plan["kind"])
        ep=inspect_episode(path)
        require(ep["meta"]["kind"]==plan["kind"],"MIXED_PROVENANCE")
        entries.append((row["split"],ep))
    require(len({ep["meta"]["fps"] for _,ep in entries})==1,"MIXED_RATE")
    split_guard(entries)
    return entries


def convert(plan_file):
    plan_file=inside(plan_file,PROJECT/"raw")
    plan=read(plan_file)
    version=safe_id(plan["id"])
    kind=plan["kind"]
    require(kind in (SYN,REAL),"BAD_KIND")
    dest=inside(PROJECT/"datasets"/kind/version,PROJECT/"datasets")
    # 数据版本只建立一次，不重用损坏版本。二次执行不能覆盖先前证据。
    require(not dest.exists(),"DUPLICATE_CONVERSION")
    dest.mkdir(parents=True)
    try:
        entries=prepare(plan)
        splits=sorted({s for s,_ in entries})
        peak=sum(Path(ep["root"],"frames.mjpg").stat().st_size*3 + len(ep["timeline"])*256*256*3 for _,ep in entries)
        require(shutil.disk_usage(dest).free > peak+CFG["minimum_free_bytes"],"LOW_DISK")
        write(dest/"conversion.json",dict(id=ID,kind=kind,version=version,source=str(plan_file),splits=splits,
              plan_sha256=sha(plan_file),space_reserved_estimate=peak, **LOCK))
        for split in splits:
            emit(dest/split,split,[ep for s,ep in entries if s==split],kind)
            print("FINALIZED",split,flush=True)
        # 关闭写入器后再由新进程独立读回。失败或进程中止时没有 READY。
        proc=subprocess.run([sys.executable,"-B",str(Path(__file__).with_name("verify.py")),str(dest)],
                            stderr=subprocess.PIPE,text=True)
        if proc.returncode:
            err=proc.stderr.strip().splitlines()
            reason=err[-1].partition(": ")[2] if err and "Reject:" in err[-1] else ""
            raise Reject(reason if reason and reason.isidentifier() else "READBACK_PROCESS_FAILED")
        require((dest/"verified.json").is_file(),"READBACK_MISSING")
        if kind==REAL and set(splits)=={"train","validation","test"}:
            write(dest/"READY.json",dict(kind=REAL,version=version,verification_sha256=sha(dest/"verified.json"),
                                        training_authorized=False))
        print(dest,flush=True)
        return dest
    except Exception as e:
        failure=dict(id=ID,version=version,kind=kind,reason=str(e) if isinstance(e,Reject) else type(e).__name__,
                     source=str(plan_file),passed=False)
        write(dest/"REJECTED.json",failure)
        write(OUT/"quarantine"/("conversion-"+version+".json"),failure)
        raise


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    cv2.setNumThreads(1)
    convert(p.parse_args().plan)
