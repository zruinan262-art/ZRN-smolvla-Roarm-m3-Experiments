"""002 离线作用域。仅当前进程改变 001 工具的输出根，保留其函数与质检约束。"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
import re
import shutil
import time
import uuid

import common as core

SOURCE = Path(__file__).resolve().parent
ROOT = core.VLA
OLD = core.BASE/"M3S-SMOL-TRAIN-001"
OLD_RUN = "prep-20261217T101359Z"
LEGACY = OLD/"reports"/OLD_RUN
ID = "M3S-SMOL-TRAIN-002"
RUN = os.getenv("M3S_MOCK_RUN","mock-20261217T113539Z")
if not re.fullmatch(r"[A-Za-z0-9_-]{1,56}",RUN):
    raise ValueError("无效批次")
P = core.BASE/ID
if P.resolve()!=P or not P.is_dir():
    raise RuntimeError("项目目录不可用")
OUT = core.inside(P/"reports"/RUN,P)
M = core.inside(P/"manifests"/RUN,P)
C = core.inside(P/"cache",P)
K = "SYNTHETIC_TEST"
RAW = core.inside(P/"raw"/K/RUN,P)
DER = core.inside(P/"derived"/K/RUN,P)
FIRST_DS = core.inside(P/"datasets"/K/RUN,P)
DS = core.inside(P/"datasets"/K/(RUN+"-v2"),P)
EP = RAW/"ball-left-001"
NS = 1_000_000_000
MS = 1_000_000
FLAGS = dict(kind=K, action_adapter="LOCKED", hardware_approved=False, actuator_commands=0,
             real_feedback_hz="NOT_VERIFIED", real_backend="DISABLED", weight_updates=0)
# 必须先绑定，随后再导入 001 的 intake、verify 和 replay 等模块，不写回旧目录。
core.PROJECT, core.ID, core.MANIFEST, core.OUT, core.RUN, core.DERIVED = P,ID,M,OUT,RUN,DER
core.SYNTH = DS
from common import read, sha, write, digest, inside, records, NAMES, TASK, jpeg, JOINTS, LOCK, FRONT, STATE


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def check(value, why):
    if not value:
        raise ValueError(why)


def next_id(group):
    return f"{group}-{uuid.uuid4().hex[:12]}"


def line(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n"


def append(handle,data):
    handle.write(line(data))


def lines(file, rows):
    with inside(file,P).open("x",encoding="utf-8") as f:
        for r in rows:
            append(f,r)


def fresh(file, payload):
    file=inside(file,P)
    check(not file.exists(),"既有文件受保护 "+file.name)
    write(file,payload)


def subpath(base, ident):
    check(isinstance(ident,str) and re.fullmatch("[A-Za-z0-9_-]{1,80}",ident),"BAD_ID")
    return inside(base/ident,base)


def guard_free(path=P):
    check(shutil.disk_usage(path).free>=2*1024**3,"LOW_DISK")
