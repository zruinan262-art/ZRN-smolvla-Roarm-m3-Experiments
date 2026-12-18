"""仅供 Windows 实测。串口不提供可变写入参数。硬件查询与摄像头各有固定身份。"""
import ctypes as c
from joint import (WIRE,rx,require,MS,Stamp,CHECK)
from rx04_once import Native

class Fixed(Native):
    def __init__(self):
        super().__init__()
        self._opened=False
        self._handle=None
        self._calls=0
        self._send=c.WinDLL("kernel32.dll",use_last_error=True).WriteFile
        self._send.argtypes=(rx.PTR,rx.PTR,rx.DWORD,rx.PTR,rx.PTR)
        self._send.restype=c.c_int

    def open_fixed(self):
        require(not self._opened,"DUPLICATE_OPEN")
        self._opened=True
        h=self.create(r"\\.\COM4",rx.GENERIC_READ|0x40000000,0,None,3,0,None)
        self.check(h!=rx.INVALID and h is not None)
        self._handle=h
        return h

    def configure_io(self,h):
        # 只设本机读写超时。禁止 SetCommState、控制线切换、清队列或更改波特率。
        expected=(0xffffffff,0,0,0,70)
        self.check(self.timeouts(h,(rx.DWORD*5)(*expected)))
        require(self.read_mode(h)==expected,"TIMEOUT_CONFIG")
        return list(expected)

    def within_limit(self):return self._calls<101

    def send105(self,h):
        require(h==self._handle and h is not None and self.within_limit() and WIRE==b'{"T":105}\n',"TX_GUARD")
        n=rx.DWORD()
        buf=c.create_string_buffer(WIRE)
        self._calls+=1
        self.check(self._send(h,buf,len(WIRE),c.byref(n),None))
        return n.value

    def close(self,h):
        self._handle=None
        super().close(h)

class Camera:
    """只读原始 MJPEG。DirectShow 的 QPC 取样与 Python 单调时钟显式对齐。"""
    def __init__(self):
        self.lib=c.WinDLL(str(CHECK/"rx08-camera.dll"),winmode=0x800)
        self.buf=c.create_string_buffer(4*1024*1024)
        self.seq=rx.DWORD(0)
        self.tick=c.c_uint64()
        for name,result,args in [
            ("start_mjpg",c.c_int,()),("release_mjpg",None,()),("frequency",c.c_uint64,()),
            ("qpc",c.c_uint64,()),("next_mjpg",rx.DWORD,(rx.DWORD,rx.PTR,rx.DWORD,rx.PTR,rx.PTR))]:
            f=getattr(self.lib,name)
            f.restype,f.argtypes=result,args
        self.freq=self.lib.frequency()
        require(self.freq>0,"QPC")
        self.clock=Stamp()
        self.offset=self.align()
        self.last_ns=0

    def align(self):
        def measure():
            t=self.clock.now()
            q=self.lib.qpc()
            u=self.clock.now()
            return dict(half_ns=(u-t+1)//2,offset_ns=(u+t)//2-q*10**9//self.freq,qpc=q,frequency=self.freq)
        best=min((measure() for _ in range(19)),key=lambda x:x["half_ns"])
        require(best["half_ns"]<500_000,"CLOCK_UNCERTAIN")
        return best

    def read(self):
        n=self.lib.next_mjpg(self.seq.value,self.buf,len(self.buf),c.byref(self.seq),c.byref(self.tick))
        if not n:
            return None
        ns=self.tick.value*10**9//self.freq+self.offset["offset_ns"]
        stamp=self.clock.anchor()
        require(self.last_ns<ns<=stamp["mono_ns"]+500_000,"CAMERA_TIME")
        self.last_ns=ns
        return self.buf.raw[:n],dict(camera_ns=ns,camera_utc_ns=ns+stamp['utc_ns']-stamp['mono_ns'],
                    qpc=self.tick.value,seq=self.seq.value,read_ns=stamp["mono_ns"],n=n)

    def __enter__(self):
        if not self.lib.start_mjpg():
            self.lib.release_mjpg()
            raise RuntimeError("CAMERA_ID_OR_FORMAT_OR_BUSY")
        return self

    def __exit__(self,*args):
        self.lib.release_mjpg()
