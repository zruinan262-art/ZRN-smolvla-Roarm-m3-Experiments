"""RX06–08。固定请求、严格单飞、静态状态判定，传输实现由调用方注入。"""
import json
import math
import os
from pathlib import Path
import sys
import threading
import time
import re

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"rx05"))
from timeline import (M1,BASE,REAL,SYN,CLOCK,ACTIVE_XYWH,ROI_SHA,Model,show_point,
                      sha,need,read,put,create,check_config,hz,COUNT,PERIOD,SITE as RX05)
sys.path.insert(0,str(HERE))
from resume_001.observations import parse,unique,FIELDS,VOLTAGE
from receive import Stamp
import windows_rx as rx

ID="M3S-SMOL-TRAIN-002.7-M1-RX06-08"
SITE=BASE/"static/rx06-08-20261217T145958Z"
CHECK=SITE/"checks"
OLD=RX05/"one-passive-observation"
SESSION=SITE/"one-connection"
DATA=SESSION/"data"
WIRE=b'{"T":105}\n'
MS=1_000_000
TIMEOUT_NS=250*MS
QUIET_NS=1500*MS
# 只接受厂商 T1051 状态字段。未知结构、控制板告警和无效样本不得进入下一阶段。
LOAD=tuple('t'+k.upper() for k in FIELDS)
TORQUE=tuple('torswitch'+k.upper() for k in FIELDS)
REQUIRED={'T','x','y','z','tit','v',*FIELDS,*LOAD,*TORQUE}
RESTRICT=dict(training_eligible=False,action_targets=0,action_adapter='LOCKED',
              motion_commands=0,torque_commands=0,reconnect_allowed=False,physical_sync_ms=None)
require=rx.require

def status_line(raw,ns):
    """保留线值。沿用已有夹爪换算和角度检查。这里不把上位机读回时间当成舵机时刻。"""
    try:
        wire=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
        require(isinstance(wire,dict) and type(wire.get("T")) is int and wire["T"]==1051,"NOT_T1051")
        require(wire.keys()==REQUIRED,"STATUS_FIELDS")
        require(all(type(x) in (int,float) and math.isfinite(x) for x in wire.values()),"VALUE_TYPE")
        row=parse(raw,ns)
        require(row is not None,"NO_STATE")
    except (ValueError,TypeError,OverflowError,RecursionError):
        raise RuntimeError("MALFORMED_JSON") from None
    loads=[wire[key] for key in LOAD]
    return dict(row,loads=loads,q_deg=list(map(math.degrees,row["q"])),
                wire_deg=list(map(math.degrees,row["wire_rad"])))

def validate_domain(row):
    # 供电范围取自厂商，J2 负载来自两台舵机的差。负载原始计数不能换算成实测电流。
    require(7<=row['volts']<=12.6,"VOLTAGE_RANGE")
    require(all(abs(v)<=(2046 if i==1 else 1023) for i,v in enumerate(row['loads'])),"LOAD_DOMAIN")
    require(all(abs(v)<=(2*math.pi if j in (0,4) else math.pi+.2)
                for j,v in enumerate(row["wire_rad"])) and
            -.2<=row["wire_rad"][5]<=math.pi+.2 and abs(row["tilt"])<4*math.pi and
            max(map(abs,row["xyz_mm"]))<1100,"STATE_DOMAIN")

def safety(row,baseline):
    validate_domain(row)
    require(row['torque']==[1]*6,"TORQUE_STATE")
    if baseline:
        require(max(abs(a-b) for a,b in zip(baseline["q"],row["q"]))<.10 and
                math.dist(baseline["xyz_mm"],row["xyz_mm"])<25,"STATIC_CHANGE")

class Trial:
    """同一物理连接。任何异常均经 finally 关闭，永不重新打开或补发。"""
    continuous=False
    def __init__(self,device,kind,clock,wait,check,reserve):
        require(kind in (REAL,SYN),"KIND")
        self.device,self.kind,self.clock,self.wait=device,kind,clock,wait
        self.check,self.reserve=check,reserve
        self.now=clock.now
        self.raw=bytearray()
        self.tx=bytearray()
        self.monitor=rx.Monitor()
        self.phase="PRECHECK"
        self.abort=threading.Event()
        self.reason=None
        self.outstanding=None
        self.start=self.stop=None
        self.calls=0
        self.last_poll=0
        self.observed=[]
        self.burst=[]
        self.preview_count=0
        self.receipt=dict(id=ID,kind=kind,clock=CLOCK if kind==REAL else 'MOCK_NS',
            **RESTRICT,events=[],requests=[],blocks=[],attempts=0,closes=0,opened=False,closed=False,
            rx06_pass=False,skipped=[],line_polls=0,serial_errors=[],anchors=[],rx07_complete=False)
        self.req=self.receipt["requests"]
        self.lock=threading.RLock()
        self.armed=False

    def event(self,state):
        self.phase=state
        self.receipt["events"].append(dict(phase=state,ns=self.now(),utc_ns=self.clock.wall()))

    def guard(self):
        require(not self.abort.is_set(),"CANCELLED")
        self.check()

    def poll(self,h):
        self.guard()
        d=self.device
        q=d.queues(h)
        if q["errors"]:
            self.receipt["serial_errors"].append(dict(q,mono_ns=self.now(),
                decoded=[v for k,v in rx.ERROR_BITS.items() if q["errors"]&k]))
            raise RuntimeError("COM_ERROR")
        if self.outstanding is None:
            require(q["tx_pending"]==0,"UNEXPECTED_TX_QUEUE")
        now=self.now()
        if now-self.last_poll>=50*MS:
            self.last_poll=now
            self.receipt["line_polls"]+=1
            require(d.query_driver(h,rx.GET_LINES)==self.receipt["lines"],"LINES_CHANGED")
        chunk=d.read(h)
        ns=self.now()
        self.calls+=1
        if not chunk:
            return b"",ns
        offset=len(self.raw)
        self.raw.extend(chunk)
        self.receipt["blocks"].append(dict(rx_ns=ns,offset=offset,size=len(chunk),
                              request=None if self.outstanding is None else self.outstanding["index"]))
        self.monitor.feed(chunk,(ns-self.receipt["open_ns"])/MS)
        tail=bytes(self.raw[max(0,offset-512):])
        if self.monitor.stop:
            raise RuntimeError(self.monitor.stop)
        if self.monitor.servos or rx.SERVO_FAIL.search(tail):
            raise RuntimeError("SERVO_COMM_FAILURE")
        require(not VOLTAGE.search(tail),"VOLTAGE_ALARM")
        require(not re.search(rb'(?i)over[ -]?temp|over[ -]?current|overheat|under[ -]?voltage|torque.{0,8}off|brownout|queue full',tail),
                "DEVICE_ALARM")
        require(not any(self.monitor.count[x] for x in ("invalid_utf8_lines","unexpected_control_bytes")),"ENCODING")
        require(self.outstanding is not None,"UNSOLICITED_INPUT")
        return chunk,ns

    def quiet_until(self,h,deadline):
        while True:
            _,ns=self.poll(h)
            if ns>=deadline:
                return
            self.wait(min(.001,(deadline-ns)/1e9))

    def validate_state(self,item):
        safety(item,self.observed[0] if self.observed else None)

    def exchange(self,h,slot,due):
        """发出时刻取 WriteFile 调用前，完成时刻取含末尾换行的 ReadFile 返回。"""
        d=self.device
        require(self.armed and self.outstanding is None and (self.continuous or len(self.req)<101),"REQUEST_LIMIT")
        if slot is None:
            require(not self.req and self.phase=="RX06" and not self.observed,"RX06_ONLY")
        else:
            require(self.phase=="RX07+08" and self.receipt["rx06_pass"] and
                    0<=slot and (self.continuous or slot<COUNT) and len(self.req)==len(self.observed) and
                    (len(self.req)==1 or self.req[-1]["slot"]<slot),"SLOT_ORDER")
        self.poll(h)
        self.guard()
        t=self.now()
        if slot is not None and (t-due>15*MS or t-self.req[-1]["tx_ns"]<95*MS):
            self.receipt["skipped"].append(dict(slot=slot,ns=t,reason="DEADLINE"))
            return
        require(t>=due,"EARLY_TX")
        r=dict(index=len(self.req),phase="RX06" if slot is None else "RX07",
               slot=slot,due_ns=due,tx_ns=t,tx_utc_ns=self.clock.wall(),valid=False,
               tx_bytes=None,rx_offset=len(self.raw),rx_ns=None)
        self.req.append(r)
        self.outstanding=r
        r["tx_ns"]=self.now()
        n=d.send105(h)
        r["write_end_ns"]=self.now()
        r["tx_bytes"]=n
        self.tx.extend(WIRE[:n])
        require(n==len(WIRE),"SHORT_WRITE")
        pending=b""
        deadline=r["tx_ns"]+TIMEOUT_NS
        while True:
            block,ns=self.poll(h)
            require(ns<=deadline,"RESPONSE_TIMEOUT")
            if not block:
                self.wait(.001)
                continue
            if "first_byte_ns" not in r:
                r["first_byte_ns"]=ns
            pending+=block
            require(len(pending)<=2048,"LONG_LINE")
            if b"\n" not in pending:
                continue
            line,_,rest=pending.partition(b"\n")
            # 只有本请求的逐字回显可以忽略一次，回显本身不能满足查询。
            if line.rstrip(b"\r")==WIRE[:-1] and not r.get("echo"):
                r["echo"]=True
                r["rx_offset"]+=len(line)+1
                pending=rest
                if b"\n" not in pending:
                    continue
                line,_,rest=pending.partition(b"\n")
            require(not rest,"MULTIPLE_RESPONSES")
            r.update(rx_ns=ns,rx_utc_ns=self.clock.wall(),rx_length=len(line)+1,latency_ms=(ns-r["tx_ns"])/MS)
            item=status_line(line,ns)
            # 含告警的完整状态也单独留证，绝不进入有效样本。
            item.update(slot=slot,index=r["index"],tx_ns=r["tx_ns"],utc_ns=r["rx_utc_ns"],
                        latency_ms=r["latency_ms"],kind=self.kind,clock=self.receipt["clock"],coalesced=False)
            r["decoded"]=item
            self.validate_state(item)
            self.guard()
            r["valid"]=True
            self.outstanding=None
            with self.lock:
                self.observed.append(item)
                if slot is not None:
                    self.burst.append(item)
            return

    def run(self):
        d=self.device
        h=None
        log=self.receipt
        require(not self.armed and log["attempts"]==0 and not log["events"],"RUN_ONCE")
        try:
            self.event("PREFLIGHT")
            log["before"]=d.inventory()
            require(log["before"]["com"]=="COM4" and log["before"]["instance_match"] and
                    log["before"]["vid_pid"]=="10C4:EA60" and log["before"]["status"]=="OK","IDENTITY")
            self.guard()
            self.reserve()
            self.guard()
            log["anchors"].append(self.clock.anchor())
            log["attempts"]=1
            h=d.open_fixed()
            log.update(opened=True,open_ns=self.now(),opened_utc_ns=self.clock.wall())
            self.armed=True
            self.event("STARTUP")
            fmt=log["dcb"]=d.state(h)
            lines=log["lines"]=d.query_driver(h,rx.GET_LINES)
            rx.check_state(fmt,lines)
            require(fmt["baud"]==115200 and fmt["flags"]==1 and lines["available"] and lines["mask"]==0,
                    "SERIAL_MODE")
            log["initial"]=d.query_driver(h,rx.GET_STATS)
            log["timeouts"]=d.configure_io(h)
            require(d.state(h)==fmt and d.query_driver(h,rx.GET_LINES)==lines,"DCB_CHANGED")
            self.quiet_until(h,self.now()+QUIET_NS)
            self.event("RX06")
            self.exchange(h,None,self.now())
            # 留出完整串口尾部及至少一个查询周期，避免把额外反馈误认作 RX07 的回复。
            self.quiet_until(h,self.now()+150*MS)
            require(len(self.observed)==1 and self.req[0]["valid"],"RX06_INVALID")
            log["rx06_pass"]=True
            self.event("RX07+08")
            self.start=self.now()+50*MS
            end=self.start+COUNT*PERIOD
            import itertools
            for k in (itertools.count() if self.continuous else range(COUNT)):
                target=self.start+k*PERIOD
                self.quiet_until(h,target)
                self.exchange(h,k,target)
            self.quiet_until(h,end)
            self.stop=end
            require(d.state(h)==fmt and d.query_driver(h,rx.GET_LINES)==lines,"FINAL_LINES")
            log["final"]=d.query_driver(h,rx.GET_STATS)
            if log["initial"]["available"] and log["final"]["available"]:
                delta={k:log["final"][k]-log["initial"][k] for k in rx.STATS}
                log["driver_delta"]=delta
                require(not any(delta[k] for k in rx.STATS[2:]),"DRIVER_ERRORS")
            log["rx07_complete"]=True
        except BaseException as exc:
            self.reason=rx.problem(exc)
        finally:
            self.armed=False
            if self.start is not None and self.stop is None:
                self.stop=max(self.start,self.now() if self.continuous else min(self.now(),self.start+COUNT*PERIOD))
            if h is not None:
                try:
                    d.close(h)
                    log.update(closed=True,closes=1,close_ns=self.now(),closed_utc_ns=self.clock.wall())
                except BaseException as e:
                    log["close_error"]=rx.problem(e)
                    self.reason=self.reason or "CLOSE_FAILED"
            self.event("FAULT" if self.reason else "CLOSED")
            log["anchors"].append(self.clock.anchor())
            log.update(reason=self.reason,start_ns=self.start,stop_ns=self.stop,
                       completed_writes=sum(r["tx_bytes"]==len(WIRE) for r in self.req),
                       write_calls=len(self.req),tx_bytes=len(self.tx),read_calls=self.calls,
                       rx=self.monitor.summary(),accepted=len(self.observed))
        return log

