"""仅回读本次已关闭的 RX06 存档。既不打开设备也不导入硬件模块。"""
from pathlib import Path
import os,sys,hashlib,json,re,math
import ctypes as c

ROOT=Path(r"F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\rx06-08-20261217T145958Z")
DATA=ROOT/"one-connection/data"
SEALED="76d54982de38c5c6330611db4aad866fc1b5cec72cabeab89089d8ff357a3ee5"
RAW="132ef5b3123b39666ccdbe26ac73822041e3dc97110e0312ac431a9cade62b85"
RECEIPT="c2e0ad269061e32b04af96821cf717af8e7b3035d0300db462a8e73d783bfe2c"
def need(v):
    if not v:raise ValueError("RX06_EVIDENCE")
def digest(v):return hashlib.sha256(v).hexdigest()

class Blob(c.Structure):
    _fields_=[("size",c.c_uint32),("ptr",c.c_void_p)]

def unseal(content):
    # 只解封经过固定摘要核验的单个串口片段，禁止交互、外部输入或覆盖。
    raw=c.create_string_buffer(content)
    b=Blob(len(content),c.addressof(raw));out=Blob()
    fn=c.WinDLL("crypt32.dll",use_last_error=True).CryptUnprotectData
    fn.argtypes=[c.c_void_p]*5+[c.c_uint32,c.c_void_p]
    fn.restype=c.c_int
    free=c.WinDLL("kernel32.dll",use_last_error=True).LocalFree
    free.argtypes=[c.c_void_p];free.restype=c.c_void_p
    need(fn(c.byref(b),None,None,None,None,1,c.byref(out)))
    try:return c.string_at(out.ptr,out.size)
    finally:
        c.memset(out.ptr,0,out.size)
        free(out.ptr)

def inspect(raw):
    # 只允许已完全终止的已知数值字段。截断数字、残缺键和无分隔符末项一律不采信。
    fmt=re.compile(rb'\s*"([a-zA-Z]+)"\s*:\s*(-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)\s*([,}])')
    allowed={"T","x","y","z","tit","v",*"bsetrg",*("t"+i for i in "BSETRG"),*("torswitch"+i for i in "BSETRG")}
    dest=dict(label="RX06_TRUNCATED_UNVERIFIED",valid=False,paired=False,training_eligible=False,raw_sha256=digest(raw),
              bytes=len(raw),lf=raw.count(b"\n"),completed_numeric={},observations=0,action=None)
    if not raw.startswith(b'{"T":1051,'):return dest
    i=1;items={}
    while i<len(raw):
        match=fmt.match(raw,i)
        if not match:break
        name=match[1].decode("ascii")
        if name not in allowed or name in items:break
        value=json.loads(match[2])
        if not math.isfinite(value):break
        items[name]=value
        i=match.end()
        if match[3]==b"}":break
    dest.update(completed_numeric=items,parsed_prefix_bytes=i,unparsed_tail_bytes=len(raw)-i,
        brace_received=b"}" in raw,missing=sorted(allowed-items.keys()))
    return dest

def main():
    need(os.name=="nt" and sys.flags.isolated and len(sys.argv)==1 and ROOT.drive=="F:")
    r=(DATA/"receiver.json").read_bytes()
    need(digest(r)==RECEIPT and json.loads(r)["closed"])
    blob=(DATA/"rx.dpapi").read_bytes()
    need(digest(blob)==SEALED)
    raw=unseal(blob)
    need(len(raw)==256 and digest(raw)==RAW)
    record=inspect(raw)
    target=ROOT/"checks/fragment.json"
    with target.open("x",encoding="utf8") as f:json.dump(record,f,indent=2,allow_nan=False)
    print("RX06 file read-back",len(raw),"bytes, hash verified, complete numeric fields",len(record["completed_numeric"]))

if __name__=="__main__":main()
