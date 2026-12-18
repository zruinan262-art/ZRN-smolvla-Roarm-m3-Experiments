"""用独立的 Rerun CLI 读回所有分块，实际统计画面、点、事件、目标数。"""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys

from common import LOCK, OUT, JOINTS, sha, read, write


def count(file):
    meta=read(file.with_suffix(".json"))
    if sha(file)!=meta["sha256"]:
        raise ValueError("RRD 文件已变化")
    p=subprocess.run([str(Path(sys.executable).with_name("rerun")),"rrd","print",str(file)],
                     check=True,capture_output=True,text=True,timeout=150)
    counts=Counter()
    for line in p.stdout.splitlines():
        match=re.search(r"with ([\d\s,]+) rows .*? - (/[^ ]+) - data columns: \[(.*)\]",line)
        if match and any(k in match[3] for k in ("EncodedImage:blob","Scalars:scalars","TextLog:text","Image:buffer")):
            counts[match[2]]+=int(re.sub(r"\D","",match[1]))
    if counts["/camera/front"]!=meta["frames"]:
        raise ValueError(f"图像数异常 {counts}")
    for joint in JOINTS:
        if counts[f"/joints/{joint}/state"]!=meta["states"] or counts[f"/joints/{joint}/action"]!=meta["actions"]:
            raise ValueError(f"关节数异常 {counts}")
    if counts["/events"]<meta.get("phone_events_approximate",0):
        raise ValueError(f"事件数异常 {counts}")
    print(file.name,counts["/camera/front"],counts["/joints/base/state"],counts["/events"])
    write(file.with_suffix(".readback.json"),dict(sha256=meta["sha256"],tool="rerun rrd print",
                                                 verified=True,counts=dict(counts),**LOCK))


if __name__=="__main__":
    for path in sorted((OUT/"replay").glob("*.rrd")):
        if ".building." not in path.name and not path.with_suffix(".readback.json").exists():
            count(path)
