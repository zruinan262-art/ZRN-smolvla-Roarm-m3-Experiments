"""接收线程只负责持续读、取时刻、核对驱动错误和内存入队。其余工作在外部。"""
import time
import queue
import threading
import re
from experiment import ID,rx,require,MS
from joint import Trial,VOLTAGE

class Reader:
    """同步句柄仅由一个线程读。发送前短暂交接句柄并复核队列，避免并发修改。"""
    def __init__(self,dev,handle,now=time.monotonic_ns):
        self.dev,self.h,self.now=dev,handle,now
        self.inbox=queue.Queue(maxsize=512)
        self.stop=threading.Event()
        self.pause=threading.Event()
        self.paused=threading.Event()
        self.resume=threading.Event()
        self.thread=threading.Thread(target=self.loop,name="RX06-raw",daemon=False)
        self.fault=None
        self.last_check=None
        self.log=dict(read_count=0,queue_checks=0,high_water_bytes=0,max_inbox=0,
                      max_read_gap_ns=0,max_read_duration_ns=0,errors=[],line_polls=0,blocks=[])
        self.last_end=None
        self.raw=bytearray()
        self.block_count=0

    def check_queue(self,where):
        s=self.dev.queues(self.h)
        t=self.now()
        self.log["queue_checks"]+=1
        self.log["high_water_bytes"]=max(self.log["high_water_bytes"],s["rx_pending"])
        if s["errors"]:
            # ClearCommError 会清标志，先封存原值再永久锁存故障，不允许下一条写入。
            self.log["errors"].append(dict(s,mono_ns=t,where=where,
                decoded=[v for k,v in rx.ERROR_BITS.items() if s["errors"]&k]))
            self.fault="COM_ERROR"
            raise RuntimeError(self.fault)
        return s

    def raw_limit(self):return 256000

    def read_once(self):
        before=self.now()
        data=self.dev.read(self.h)
        end=self.now()
        n=len(data)
        log=self.log
        log["read_count"]+=1
        gap=0 if self.last_end is None else before-self.last_end
        log["max_read_gap_ns"]=max(log["max_read_gap_ns"],gap)
        log["max_read_duration_ns"]=max(log["max_read_duration_ns"],end-before)
        self.last_end=end
        if n:
            # 即使这个块同时伴有越限也先保存原始字节，故障块不会送入有效解析通道。
            offset=len(self.raw)
            self.raw.extend(data)
            meta=dict(offset=offset,size=n,begin_ns=before,rx_ns=end,gap_ns=gap,delivered=False)
            log["blocks"].append(meta)
            require(len(self.raw)<=self.raw_limit(),"EXCESS_RAW")
        s=self.check_queue("after_read")
        if self.last_check is None or end-self.last_check>=50*MS:
            self.last_check=end
            log["line_polls"]+=1
            lines=self.dev.query_driver(self.h,rx.GET_LINES)
            require(lines.get("available") and lines["mask"]==0,"LINES_CHANGED")
        if n:
            meta.update(rx_pending=s["rx_pending"],tx_pending=s["tx_pending"])
            self.inbox.put_nowait((data,meta))
            log["max_inbox"]=max(log["max_inbox"],self.inbox.qsize())

    def loop(self):
        try:
            while not self.stop.is_set():
                if self.pause.is_set():
                    self.paused.set()
                    self.resume.wait()
                    self.paused.clear()
                    continue
                self.read_once()
        except BaseException as e:
            self.fault=self.fault or ("INBOX_OVERRUN" if isinstance(e,queue.Full) else rx.problem(e))
        finally:
            self.stop.set()

    def check(self):
        if self.fault:
            raise RuntimeError(self.fault)
        require(not self.stop.is_set(),"READER_STOPPED")

    def hold(self):
        self.check()
        self.resume.clear()
        self.pause.set()
        # 这里不是增加第二个请求。交接期间仍有 Windows 驱动队列，发送前必须再次检查。
        limit=time.monotonic()+.050
        while not self.paused.wait(.001):
            self.check()
            require(time.monotonic()<limit,"HANDOFF_TIMEOUT")
        self.check()

    def release(self):
        self.pause.clear()
        self.resume.set()

    def finish(self):
        self.stop.set()
        self.release()
        if self.thread.ident is not None:
            self.thread.join(.060)
        if self.thread.is_alive():
            self.fault=self.fault or "READ_NOT_FINISHED"

    def take(self):
        self.check()
        try:
            data,m=self.inbox.get_nowait()
        except queue.Empty:
            return b"",None
        m.update(delivered=True,dispatch_ns=self.now())
        return data,m

class StreamTrial(Trial):
    """沿用 RX06-08 单开单关、固定请求、静态变化检查和 100 槽调度。"""
    def __init__(self,dev,kind,clock,wait,ready,reserve):
        super().__init__(dev,kind,clock,wait,ready,reserve)
        self.receipt["id"]=ID
        self.receipt["receiver"]="RX06-FIX-001"
        self.device.trial=self

    def poll(self,h):
        self.guard()
        if not hasattr(self.device,"reader"):
            self.device.start_reader(h)
        p=self.device.reader
        chunk,m=p.take()
        self.calls+=1
        if not chunk:
            return b"",self.now()
        ns=m["rx_ns"]
        offset=len(self.raw)
        require(offset==m["offset"],"STREAM_ORDER")
        self.raw.extend(chunk)
        self.receipt["blocks"].append(dict(rx_ns=ns,offset=offset,size=len(chunk),
                              request=None if self.outstanding is None else self.outstanding["index"]))
        self.monitor.feed(chunk,(ns-self.receipt["open_ns"])/MS)
        tail=bytes(self.raw[max(0,offset-512):])
        if self.monitor.stop:raise RuntimeError(self.monitor.stop)
        require(not self.monitor.servos and not rx.SERVO_FAIL.search(tail),"SERVO_COMM_FAILURE")
        require(not VOLTAGE.search(tail),"VOLTAGE_ALARM")
        require(not re.search(rb'(?i)over[ -]?temp|over[ -]?current|overheat|under[ -]?voltage|torque.{0,8}off|brownout|queue full',tail),"DEVICE_ALARM")
        require(not any(self.monitor.count[x] for x in ("invalid_utf8_lines","unexpected_control_bytes")),"ENCODING")
        require(self.outstanding is not None and ns>=self.outstanding["tx_ns"],"UNSOLICITED_INPUT")
        return chunk,ns

    def exchange(self,h,slot,due):
        p=self.device.reader
        p.hold()
        try:
            # 旧层再次执行 poll、guard、发包上限和超时检查。只有 send105 成功后才会恢复读。
            super().exchange(h,slot,due)
            p.check()
        finally:
            p.release()

    def run(self):
        d=self.device
        log=super().run()
        log["driver"]=getattr(d,"diagnostics",{})
        log["prepared_requests"]=len(log["requests"])
        log["write_calls"]=getattr(d,"_calls",log["write_calls"])
        p=getattr(d,"reader",None)
        if p is not None:
            log["reader"]=p.log
            log["serial_errors"]=p.log["errors"]
            log["line_polls"]=p.log["line_polls"]
            log["reader_reason"]=p.fault
            # 原始证据在句柄关闭后合并。存在错误时未进入解析器的数据只供诊断。
            if p.fault and not log["reason"]:
                self.reason=log["reason"]=p.fault
                log["rx07_complete"]=False
                self.phase="FAULT"
            if p.fault and log["requests"] and log["requests"][-1]["valid"]:
                # 发生尾部越限时，从严撤销最近一个尚有嫌疑的应答。
                last=log["requests"][-1]
                last["valid"]=False
                last["excluded"]=p.fault
                with self.lock:
                    if self.observed and self.observed[-1]["index"]==last["index"]:
                        self.observed.pop()
                    if self.burst and self.burst[-1]["index"]==last["index"]:
                        self.burst.pop()
                    log["accepted"]=len(self.observed)
                    if last["slot"] is None: log["rx06_pass"]=False
            if len(p.raw)>len(self.raw):
                log["quarantine_offset"]=len(self.raw)
                self.raw.extend(p.raw[len(self.raw):])
            import hashlib
            log.update(raw_size=len(self.raw),raw_sha256=hashlib.sha256(self.raw).hexdigest())
            # 重新确定 UTC，仅由同一主机单调时钟映射。实际配对使用 rx_ns。
            if log["anchors"]:
                a=log["anchors"][0]
                for req in log["requests"]:
                    if req.get("rx_ns") is not None:
                        req["parser_wall_ns"]=req.get("rx_utc_ns")
                        req["rx_utc_ns"]=a["utc_ns"]+req["rx_ns"]-a["mono_ns"]
                        if "decoded" in req:
                            req["decoded"]["utc_ns"]=req["rx_utc_ns"]
        return log
