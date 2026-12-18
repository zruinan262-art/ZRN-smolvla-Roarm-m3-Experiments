"""RX04。单次只读，核实立即返回模式后，越限时只保留一次已排队片段。"""
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rx03_once as prev
import windows_rx as rx
from overrun_evidence import OverrunEvidence

ID = "M3S-SMOL-TRAIN-002.7-M1-RX04"
SITE = Path(r"F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\static\rx-20261217T142711Z")
CHECK, OBS = SITE/"checks", SITE/"observations"
SOURCES = (*prev.SOURCES, "rx04_once.py", "overrun_evidence.py")
IMMEDIATE = (0xffffffff,0,0,0,0)


class Blob(c.Structure):
    _fields_ = [("size",rx.DWORD),("data",rx.PTR)]


def dpapi(raw, decrypt=False):
    # 只保护本次内存数据或回读刚刚写入的密文。没有通用文件参数，不输出明文。
    lib = c.WinDLL("crypt32.dll",use_last_error=True)
    release = c.WinDLL("kernel32.dll",use_last_error=True).LocalFree
    release.argtypes,release.restype = (rx.PTR,),rx.PTR
    fn = lib.CryptUnprotectData if decrypt else lib.CryptProtectData
    fn.argtypes = (c.POINTER(Blob),rx.PTR,rx.PTR,rx.PTR,rx.PTR,rx.DWORD,c.POINTER(Blob))
    fn.restype = c.c_int
    buf = c.create_string_buffer(raw)
    source, result = Blob(len(raw),c.cast(buf,rx.PTR)), Blob()
    # CRYPTPROTECT_UI_FORBIDDEN，不使用机器级共享密钥。
    rx.Win.check(fn(c.byref(source),None,None,None,None,1,c.byref(result)))
    try:
        return c.string_at(result.data,result.size)
    finally:
        if result.data:
            if decrypt:
                c.memset(result.data,0,result.size)
            release(result.data)
        c.memset(buf,0,len(buf))


class Native(rx.Win):
    """只新增主机的 GetCommTimeouts 核查。沿用原同步读取和同一只读句柄。"""
    def __init__(self):
        super().__init__()
        self.get_timeouts = c.WinDLL("kernel32.dll",use_last_error=True).GetCommTimeouts
        self.get_timeouts.argtypes, self.get_timeouts.restype = (rx.PTR,rx.PTR), c.c_int

    def read_mode(self,h):
        values = (rx.DWORD*5)()
        self.check(self.get_timeouts(h,values))
        return tuple(values)

    def limited(self,h,n):
        rx.require(type(n) is int and 0<n<=len(self.buf),"QUEUE_BOUND")
        done = rx.DWORD()
        self.check(self.receive(h,self.buf,n,c.byref(done),None))
        rx.require(done.value<=n,"READ_BOUND")
        return self.buf.raw[:done.value]


class Probe:
    """在 RX03 的数据处理之前分离损坏段。任何队列错误仍原样交回 RX02 结束窗口。"""
    def __init__(self,dev):
        self.dev = dev
        self.inventory, self.state = dev.inventory, dev.state
        self.open_rx, self.close = dev.open_rx, dev.close
        self.query_driver = dev.query_driver
        self.mode = None
        self.normal = bytearray()
        self.fragment = b""
        self.at = None
        self.witness = OverrunEvidence(dev.queues,self.preserve)
        self.queues = self.witness.queues

    @property
    def audit(self):
        return getattr(self.dev,"audit",None)

    def configure(self,h,d):
        rx.require(d["baud"]==115200,"UNEXPECTED_BAUD")
        self.dev.configure(h,d)
        self.mode = self.dev.read_mode(h)
        rx.require(self.mode==IMMEDIATE,"READ_NOT_IMMEDIATE")
        self.witness.nonblocking_verified = True

    def preserve(self,h,n):
        rx.require(self.at is None and self.mode==IMMEDIATE,"NO_SECOND_READ")
        self.at = time.monotonic_ns()
        self.fragment = self.dev.limited(h,n)
        return self.fragment

    def read(self,h):
        packet = self.dev.read(h)
        self.normal.extend(packet)
        return packet


class Once(prev.Once):
    def open_rx(self):
        rx.require(self.eligible and self.attempts==0,"ONE_OPEN_ONLY")
        self.eligible = False
        with (self.folder/"attempt.json").open("x",encoding="utf8") as f:
            json.dump(dict(id=ID,utc=rx.utc(),port="COM4",access="GENERIC_READ",exclusive=True,
                           allowed_attempts=1,tx_allowed=False),f)
            f.flush()
            os.fsync(f.fileno())
        self.attempts += 1
        return self.device.open_rx()


def acquire(dev,folder,*,real=False,**clock):
    p = Probe(dev)
    w = Once(p,folder,real)
    # 缩短空队列轮询等待。真实窗口由 RX02 的单调时钟限制，报警及超时退出不重试。
    def idle(delay):
        time.sleep(min(.001,delay))
    clock.setdefault("pause",idle)
    row = rx.listen(w,1,**clock)
    row["receiver_id"],row["id"] = row["id"],ID
    row.update(open_attempts=w.attempts,successful_closes=w.closes,reads=w.calls,
               block_times_ns=w.receipts,alerts=w.alerts,reported_t1051=w.reported,
               feedback=w.data.summary(),rows=w.data.rows,read_mode=p.mode,
               fragment=p.witness.record,fragment_request_ns=p.at,arm_commands=0,
               physical_power_measured=False,paired_samples=0,next_phase=False,
               reconnect_allowed=False,reset_confirmed=None)
    if w.data.reason and w.data.reason not in row["faults"]:
        row["faults"].append(w.data.reason)
    if row["rx"]["sha256"]!=hashlib.sha256(p.normal).hexdigest():
        row["faults"].append("RX_DIGEST")
    # 仅用白名单标记做诊断，绝不将异常片段交给关节同步或动作解析器。
    if p.fragment:
        mon = rx.Monitor()
        mon.feed(p.fragment,0)
        row["fragment"]["marker_list"] = mon.events
        row["fragment"]["servo_failures"] = dict(mon.servos)
        row["fragment"]["lengths"] = dict(lines=p.fragment.count(b"\n"),
            nonprintable=sum(x not in (9,10,13) and not 32<=x<127 for x in p.fragment))
    return row,bytes(p.normal),p.fragment


def save_payload(folder,name,data):
    if not data:
        return None
    path = folder/(name+".dpapi")
    sealed = dpapi(data)
    with path.open("xb") as f:
        f.write(sealed)
    reread = path.read_bytes()
    rx.require(reread==sealed and dpapi(reread,True)==data,"ENCRYPTED_READBACK")
    return dict(file=path.name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                sealed_bytes=len(sealed),sealed_sha256=hashlib.sha256(sealed).hexdigest(),
                scope="DPAPI_CURRENT_USER",roundtrip_verified=True,training_eligible=False)


def main():
    rx.require(os.name=="nt" and sys.flags.isolated and sys.dont_write_bytecode
               and len(sys.argv)==1 and SITE.drive=="F:" and rx.DURATION==10,"SCOPE")
    files = {name:prev.sha(HERE/name) for name in SOURCES}
    a = prev.load(CHECK/"onsite.json")
    cfg = prev.load(HERE/"phase1.json")
    rx.require(a["id"]==ID and a["files"]==files and a["selected"]==1
               and a["scope"]=="COM4_PASSIVE_RX_ONLY" and a["duration_s"]==10
               and a["open_limit"]==1 and a["tx_limit"]==0 and not a["reconnect"]
               and a["conditions_unchanged"] and a["main_power_switch"]=="OFF"
               and a["servo_power_isolated"] and a["arm_reliably_supported"]
               and a["usb_type_c"]=="CONNECTED" and a["preserve_errors"]
               and cfg["action_adapter"]=="LOCKED" and not cfg["training_eligible"]
               and not cfg["hardware_next_phase"] and shutil.disk_usage(SITE).free>2**31,"AUTH")
    prev_run = prev.load(prev.OBS/"open.json")
    rx.require(prev_run["closed"] and prev_run["successful_closes"]==1 and
               a["previous_open_sha256"]==prev.sha(prev.OBS/"open.json"),"PREVIOUS_RECORD")
    test = b"RX04 local test \x00\xff"
    rx.require(dpapi(dpapi(test),True)==test,"ARCHIVE_PREFLIGHT")
    dev = Native()
    OBS.mkdir(exist_ok=False)
    rx.store(OBS/"started.json",dict(id=ID,utc=rx.utc(),files=files,preview=prev.preview(),
             onsite_sha256=prev.sha(CHECK/"onsite.json"),local_storage_selftest=True))
    print("RX04 preflight COM4, one read-only attempt",flush=True)
    row,normal,extra = acquire(dev,OBS,real=True)
    # 存储与二次校验均在释放唯一串口句柄之后执行。
    row["sealed"] = {}
    for name,data in (("passive",normal),("quarantine",extra)):
        if data:
            try:
                row["sealed"][name] = save_payload(OBS,name,data)
            except Exception as exc:
                row["faults"].append("SAVE_"+name+"_"+rx.problem(exc))
    rx.store(OBS/"open.json",row)
    status = "CLOSED_ONCE" if row["full_window"] and row["closed"] and not row["faults"] else "STOPPED"
    rx.store(OBS/"finished.json",dict(id=ID,utc=rx.utc(),status=status,next_phase=False,
             open_sha256=prev.sha(OBS/"open.json"),preview=prev.preview()))
    print("RX04",status,"reads",row["reads"],"rx",len(normal),"quarantined",len(extra),
          "tx",row["application_tx_bytes"],"closed",row["closed"],"faults",row["faults"],flush=True)
    return 0 if status=="CLOSED_ONCE" else 2


if __name__=="__main__":
    sys.exit(main())
