"""RX06-FIX-001。使用已有的唯一独占句柄和固定写入实现。仅申请主机队列与超时。"""
import ctypes as c
import time
from experiment import CHECK,read,rx,require,MS
from native import Fixed
from reader import Reader
from device_status import inspect_driver

READ_MODE=(0xffffffff,0xffffffff,2,0,70)

class GuardedStream:
    """设备边界在测试和实机上使用相同的交接规则。"""
    def start_reader(self,h):
        self.reader=Reader(self,h,self.trial.now)
        self.reader.thread.start()

    def send105(self,h):
        p=self.reader
        p.check()
        require(p.paused.is_set() and p.pause.is_set(),"READER_ACTIVE")
        q=p.check_queue("before_tx")
        if q["rx_pending"] or q["tx_pending"] or not p.inbox.empty():
            raise RuntimeError("BUS_NOT_QUIET")
        require(self.query_driver(h,rx.GET_LINES)==self.trial.receipt["lines"],"LINES_CHANGED")
        self.trial.guard()
        r=self.trial.outstanding
        require(r is not None and r["tx_bytes"] is None,"PENDING_ONLY")
        r["tx_utc_ns"]=self.trial.clock.wall()
        r["tx_ns"]=self.trial.now()
        n=super().send105(h)
        p.release()
        return n

    def close(self,h):
        # 错误先锁存，不清队列、不补读或发恢复包。关闭前只取本地只读计数。
        p=getattr(self,"reader",None)
        try:
            if p is not None:
                p.finish()
                if p.thread.is_alive():
                    self.diagnostics["reader_still_active"]=True
                else:
                    try:
                        self.diagnostics["at_close"]=self.query_driver(h,rx.GET_STATS)
                        initial=self.trial.receipt.get("initial",{})
                        at_close=self.diagnostics["at_close"]
                        if initial.get("available") and at_close.get("available"):
                            delta={k:at_close[k]-initial[k] for k in rx.STATS}
                            self.diagnostics["delta_at_close"]=delta
                            if any(delta[k] for k in rx.STATS[2:]):
                                p.fault=p.fault or "DRIVER_ERRORS"
                        if not p.fault:
                            q=p.check_queue("closing")
                            self.diagnostics["queue_at_close"]=q
                            if not p.inbox.empty() or q["rx_pending"] or q["tx_pending"]:
                                p.fault="UNCONSUMED_AT_CLOSE"
                    except BaseException as ex:
                        p.fault=p.fault or rx.problem(ex)
        finally:
            super().close(h)

class Host(GuardedStream,Fixed):
    def __init__(self):
        super().__init__()
        self.diagnostics={}
        k=c.WinDLL("kernel32.dll",use_last_error=True)
        self.setup=k.SetupComm
        self.setup.argtypes,self.setup.restype=(rx.PTR,rx.DWORD,rx.DWORD),c.c_int
        self.properties=k.GetCommProperties
        self.properties.argtypes,self.properties.restype=(rx.PTR,rx.PTR),c.c_int

    def inventory(self):
        info=inspect_driver()
        self.diagnostics["pnp"]=info
        expected=read(CHECK/"metadata.json")["status"]
        require(not info["possible_clients"] and len(info["driver"])==1 and
                info["driver"]==expected["driver"] and info["driver"][0]["IsSigned"] and
                info["service"]["Started"] and info["service"]["State"]=="Running","DRIVER_OR_CLIENT")
        return super().inventory()

    def capacities(self,h):
        # COMMPROP 前部字段固定，DWORD 11/12 为驱动报告的当前收发队列，0 表示未知。
        data=(rx.DWORD*1024)()
        if not self.properties(h,c.byref(data)):
            return dict(available=False,winerror=c.get_last_error())
        length=data[0]&0xffff
        if length<52:return dict(available=False,length=length)
        return dict(available=True,length=length,max_tx=data[3],max_rx=data[4],
                    current_tx=data[11] or None,current_rx=data[12] or None)

    def configure_io(self,h):
        # 在真正读取前申请缓冲。串口的波特率、DCB、DTR/RTS 均沿用且验证不变。
        p=self.diagnostics
        p["initial_queue"]=self.queues(h)
        if p["initial_queue"]["errors"]:
            self.trial.receipt["serial_errors"].append(dict(p["initial_queue"],mono_ns=self.trial.now(),
                where="initial",decoded=[v for k,v in rx.ERROR_BITS.items() if k&p["initial_queue"]["errors"]]))
            raise RuntimeError("COM_ERROR")
        require(not p["initial_queue"]["tx_pending"] and not p["initial_queue"]["rx_pending"],"OPEN_NOT_QUIET")
        p["before"]=self.capacities(h)
        max_rx=p["before"].get("max_rx")
        requested=min(max_rx,65536) if max_rx and max_rx!=0xffffffff else 65536
        tx=p["before"].get("current_tx") or 4096
        p.update(request_rx=requested,request_tx=tx)
        self.check(self.setup(h,requested,tx))
        p["after"]=self.capacities(h)
        self.check(self.timeouts(h,(rx.DWORD*5)(*READ_MODE)))
        require(self.read_mode(h)==READ_MODE,"HOST_TIMEOUT")
        return list(READ_MODE)
