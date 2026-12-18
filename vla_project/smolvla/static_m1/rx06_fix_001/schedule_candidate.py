"""RX06-FIX-001 采后调度候选。只允许 SYNTHETIC_TEST，不能复用这次的真实串口授权。"""
import time
from experiment import MS,PERIOD,COUNT,SYN,require
from reader import Reader,StreamTrial

class DeadlineReader(Reader):
    # 这次 ReadFile 最长约 32 ms。待发前 36 ms 且无请求时避免新增长阻塞读。
    target=None
    guarded_polls=0
    def read_once(self):
        t=self.target
        if t is not None and self.dev.trial.outstanding is None and self.now()>=t-36*MS:
            pending=self.check_queue("idle_before_slot")
            self.guarded_polls+=1
            if not pending["rx_pending"]:
                require(not pending["tx_pending"],"UNEXPECTED_TX_QUEUE")
                self.pause.wait(.00075)
                return
        super().read_once()

class DeadlineTrial(StreamTrial):
    def __init__(self,dev,kind,*args):
        require(kind==SYN,"OFFLINE_ONLY")
        super().__init__(dev,kind,*args)
        self.trace=[]
    def quiet_until(self,h,deadline):
        if self.start is not None and deadline<self.start+COUNT*PERIOD:
            # 保持 100 ms 绝对时间格。先等满最小发送间隔，保留既有 15 ms 迟到及 95 ms 防突发门槛。
            target=max(deadline,self.req[-1]["tx_ns"]+95*MS)
            self.device.reader.target=target
            self.trace.append(dict(due_ns=deadline,earliest_ns=target))
            return super().quiet_until(h,target)
        return super().quiet_until(h,deadline)
    def exchange(self,h,slot,due):
        if slot is not None:self.trace[-1].update(handoff_ns=self.now())
        try:
            return super().exchange(h,slot,due)
        finally:
            self.device.reader.target=None
