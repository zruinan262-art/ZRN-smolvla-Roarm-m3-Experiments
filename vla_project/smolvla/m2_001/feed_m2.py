"""对接经独立放行的 M1 格式观测源。只有输入回调，无开口、发包和扭矩方法。"""
from record_m2 import pair,MODEL,MS,N,PERIOD

class Feed:
    def __init__(self,recorder,read_preview):
        self.rec=recorder
        self.read_preview=read_preview
        self.last=None

    def accepted(self,request):
        # 只在上游已通过完整报文、通信错误与当次设备状态检查后调用。
        self.rec.state(request)

    def failure(self,reason):
        self.last=None
        self.rec.on_source_error(reason)

    def image(self,meta,jpeg):
        # 原生相机回调在预览抽帧之前提供数据，不以浏览器刷新时间作为采集时间。
        rec=self.rec
        with rec.lock:
            rec.frame(meta,jpeg)
            if rec.phase!="recording" or not rec.requests:return
            r=rec.requests[-1]
            if self.last and r["index"]==self.last[0]:return
            selected=pair.choose(r["slot"],rec.start,rec.start+N*PERIOD,[meta],r["decoded"])
            if selected["paired_index"] is not None:
                self.last=(r["index"],meta,jpeg,r["decoded"],selected["host_gap_ms"])

    def read(self,shown,visible):
        info,frame=self.read_preview(shown,visible)
        with self.rec.lock:
            info.update(stage="TEST",joint=None)
            if self.rec.phase=="recording" and self.last:
                _,m,jpg,state,gap=self.last
                age=(self.rec.clock()-m["camera_ns"])/MS
                if 0<=age<=250:
                    info.update(seq=m["seq"],utc_ms=m["camera_utc_ns"]//MS,age=age,
                        joint=pair.point(state,MODEL,self.rec.status()["hz"],gap))
                    frame=b"" if shown==m["seq"] else jpg
        return info,frame
