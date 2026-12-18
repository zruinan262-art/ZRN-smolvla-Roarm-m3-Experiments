"""002.1 / DRAG-A 复用指定版本的反馈解析。不 import roarm_sdk，不构造串口对象。"""
from __future__ import annotations

import ast
from functools import lru_cache
from hashlib import sha1
import math
from types import SimpleNamespace

from m2 import C, SOURCE, check, read, inside
from protocol import six

PIN=read(SOURCE/"sdk.lock.json")
REV=PIN["commit"]
UP=C/"waveshare_roarm_sdk"/REV
FIELDS=("b","s","e","t","r","g")


@lru_cache(maxsize=None)
def checked(path):
    """先校验 Git blob（含头），固定版本的十个上游文件均在 F 盘。"""
    blob=inside(UP/path,UP).read_bytes()
    oid=sha1(b"blob "+str(len(blob)).encode()+b"\0"+blob).hexdigest()
    check(oid==PIN["files"][path],"UPSTREAM_BLOB_MISMATCH")
    return blob.decode("utf-8-sig")


def extract(module,owner,selected,namespace):
    tree=ast.parse(checked("roarm_sdk/"+module+".py"))
    body=tree.body if owner is None else next(x.body for x in tree.body if isinstance(x,ast.ClassDef)
                                               and x.name==owner)
    selected=[x for x in body if isinstance(x,ast.FunctionDef) and x.name in selected]
    check(all(not f.decorator_list and not any(isinstance(n,(ast.Import,ast.ImportFrom,ast.Global))
          or (isinstance(n,ast.Attribute) and n.attr.startswith("__")) for n in ast.walk(f)) for f in selected),
          "SDK_SCOPE_CHANGED")
    exec(compile(ast.Module(body=selected,type_ignores=[]),"pinned_sdk/"+module,"exec"),namespace)
    return {f.name:[f.lineno,f.end_lineno] for f in selected}


@lru_cache(maxsize=1)
def getter():
    # 只有反馈格式转换和列表切片两个函数。省去硬件构造、串口、HTTP 和 SDK 的写线程。
    scope={"math":math,"__builtins__":{"isinstance":isinstance,"list":list}}
    extract("common",None,{"handle_m3_feedback"},scope)
    extract("generate","CommandGenerator",{"joints_radian_get"},scope)
    return scope["handle_m3_feedback"],scope["joints_radian_get"]


def parse_wire(wire):
    """输入固件域的六轴 rad。模拟帧没有板端 xyz/tit，这四个槽位不参与切片或 FK。"""
    raw=six(wire).tolist()
    decode,read_joints=getter()
    data=dict(zip(FIELDS,raw,strict=True),tit=None)
    values=decode([None,None,None],data,"angular_direct")
    reader=SimpleNamespace(type="roarm_m3",feedback_get=lambda:values)
    q=six(read_joints(reader)).tolist()
    check(q[:5]==raw[:5] and abs(q[5]+raw[5]-math.pi)<1e-12,"SDK_DOMAIN")
    return q


def read_curve(data):
    """SDK JSON 仅有墙钟和关节观测。过短、坏值和逆序一律不补齐。"""
    check(isinstance(data,list) and len(data)>=2,"SDK_TOO_SHORT")
    previous=None
    for row in data:
        check(isinstance(row,dict) and set(row)=={"timestamped","radians"},"SDK_SCHEMA")
        t=row["timestamped"]
        check(type(t) in (int,float) and math.isfinite(t) and t>=0 and
              (previous is None or t>previous),"SDK_TIMESTAMP")
        six(row["radians"])
        previous=t
    return data
