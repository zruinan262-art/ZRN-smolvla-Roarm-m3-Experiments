"""仅内存字节流。验证官方收包器在拆包、粘包、杂行时的语义，计算 USB 预算。"""
from __future__ import annotations
from m2 import *
from sdk_io import checked, extract, FIELDS, parse_wire
from sampling import stats
from collections import Counter
from types import SimpleNamespace
import math


def unique(pairs):
    obj=dict(pairs)
    check(len(obj)==len(pairs),"DUP_KEY")
    return obj


def observation(data):
    """不管角度是否有变化，标准 1051 都不带逐轴的读取成功证据。"""
    check(isinstance(data,dict) and type(data.get("T")) is int and data["T"]==1051,"NOT_FEEDBACK")
    nums=("x","y","z","tit",*FIELDS)
    check(all(type(data.get(k)) in (int,float) and math.isfinite(data[k]) for k in nums),"MISSING_OR_NONFINITE")
    raw=[data[k] for k in FIELDS]
    check(not (abs(raw[4]-math.pi)<1e-5 and abs(raw[5])<1e-5),"HISTORICAL_J5_J6_SIGNATURE")
    return dict(wire=raw,angles=parse_wire(raw),freshness="UNPROVEN",qualifies_as_fresh=False,
                actual_target=None)


class PassiveFramer:
    """将观察到的每个换行归档为一个事件，不能用最后一行覆盖前一行。"""
    def __init__(self):
        self.pending=b""
        self.skip=False
        self.rejected=Counter()
        self.samples=[]
    def feed(self,block):
        while block:
            chunk,sep,block=block.partition(b"\n")
            if not self.skip:
                if len(self.pending)+len(chunk)>2048:
                    self.skip=True
                    self.rejected["LINE_TOO_LONG"]+=1
                    self.pending=b""
                else:
                    self.pending+=chunk
            if not sep:
                break
            if not self.skip:
                try:
                    item=json.loads(self.pending.decode("utf-8"),object_pairs_hook=unique)
                    self.samples.append(observation(item))
                except (UnicodeError,json.JSONDecodeError,RecursionError,OverflowError):
                    self.rejected["UNPARSEABLE"]+=1
                except ValueError as e:
                    self.rejected[str(e) if len(str(e))<=32 else "UNPARSEABLE"]+=1
            self.pending=b""
            self.skip=False
    def finish(self):
        if self.pending:
            self.rejected["TRUNCATED"]+=1
            self.pending=b""


def fake_bytes(q):
    # 长度场景的占位值仅用于仿真；字段名和输出格式来自 0.84 示例。
    v={"T":1051,"x":301.234,"y":-43.212,"z":105.0,"tit":0.56,
       **{k:round(x,7) for k,x in zip(FIELDS,q,strict=True)}}
    v.update({"t"+k.upper():0 for k in FIELDS})
    v.update({"torswitch"+k.upper():1 for k in FIELDS})
    v["v"]=1200
    return (json.dumps(v,separators=(",",":"),allow_nan=False)+"\r\n").encode()


def sdk_burst():
    # 只提取上游 ReadLine.readline，不载入串口库。读端是有限长度 bytes，时钟为计数器。
    d=SimpleNamespace(t=0.)
    def step():
        d.t+=.001
        return d.t
    scope=dict(time=SimpleNamespace(time=step),__builtins__=dict(min=min,max=max,len=len))
    loc=extract("common","ReadLine",{"readline"},scope)
    class Buffer:
        def __init__(self,block):
            self.block=block
        @property
        def in_waiting(self):
            return len(self.block)
        def read(self,n):
            result,self.block=self.block[:n],self.block[n:]
            return result
    buf=b'{"T":1051,"mock":1}\r\n{"T":1051,"mock":2}\r\n'
    r=SimpleNamespace(buf=bytearray(),s=Buffer(buf),frame_start=b"{",frame_end=b"}\r\n",
                      max_frame_length=512,timeout=.1)
    first=json.loads(scope["readline"](r))
    second=scope["readline"](r)
    check(first=={"T":1051,"mock":2} and second is None,"SDK_FRAME_SELECTION")
    return dict(test="two short CRLF lines in one read",source=loc,offered=2,returned=1,
                selected_mock_index=first["mock"],older_line_not_returned=True)


def main():
    src=checked("roarm_sdk/common.py")
    check("flat_list = json.dumps(lst)" in src and "self.rl.clear_buffer()" in src and
          "self._serial_port.reset_input_buffer()" in src and
          "self.max_frame_length = 512" in src and "self.buf.rfind(self.frame_end)" in src,"READ_SOURCE")
    sdk=sdk_burst()
    rows=records(EP/"states.jsonl")
    check(all(x["source"]=="VIRTUAL_ENCODERS" and x["kind"]==K for x in rows),"NOT_SYNTHETIC")
    packets=[fake_bytes(s["positions_rad"]) for s in rows]
    items=b"boot log\r\n"+b'{"ok":1}\r\n'+b"".join(packets)+b'{"T":1051}\r\n'+b'{"T":'
    f=PassiveFramer()
    for a in range(0,len(items),41):
        f.feed(items[a:a+41])
    f.finish()
    check(len(f.samples)==len(rows) and all(not x["qualifies_as_fresh"] for x in f.samples)
          and f.rejected==dict(UNPARSEABLE=1,NOT_FEEDBACK=1,MISSING_OR_NONFINITE=1,TRUNCATED=1),
          "FRAMING_CHANGED")
    sizes=[len(p) for p in packets]
    baud=115200
    # 0.1.1 使用默认 JSON 空白和一个换行符，计入请求的字节预算。不执行请求。
    request_bytes=11
    scen=[]
    for length in sorted({min(sizes),max(sizes),324,512}):
        rx=length*10000/baud
        total=(request_bytes+length)*10000/baud
        scen.append(dict(reply_bytes=length,rx_ms=round(rx,4),request_reply_wire_ms=round(total,4),
           remaining_20hz_ms=round(50-total,4),remaining_10hz_ms=round(100-total,4),
           excludes="servo polls, board scheduling, USB latency, competing telemetry, timeout and retries"))
    out=dict(**FLAGS,id=ID+".4/DRAG-E",measured_baud=False,assumed_baud=baud,bits_per_byte=10,
        request_size_assumed=request_bytes,synthetic_body="0.84 fields / placeholder non-joint values",
        burst=sdk,reply_bytes=stats(sizes),scenarios=scen,valid_json_feedback=len(f.samples),
        fresh_proven=0,framing_rejections=dict(f.rejected),real_benchmark="NOT_VERIFIED",
        decision="FIRST_TEST_20_THEN_10_IF_AUTHORIZED",action_label="ACTION_LABEL_UNAVAILABLE")
    fresh(OUT/"serial.json",out)
    print("PASS synthetic packets",len(f.samples),dict(f.rejected),"fresh verified",out["fresh_proven"],
          "sizes",out["reply_bytes"],"burst",sdk)


if __name__=="__main__":
    main()
