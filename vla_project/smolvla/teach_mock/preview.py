"""002.6 用原始无叠字 RGB 生成衍生预览。每一帧标合成，文件里不含真实用户视频。"""
from m2 import *
from fractions import Fraction
import av
import cv2
import numpy as np
import subprocess
from webm import pts

cv2.setNumThreads(1)


def preview():
    src=read(OUT/"demo.json")
    directory=OUT/"replay"
    directory.mkdir(exist_ok=True)
    mp4=directory/"SYNTHETIC_TEST.mp4"
    webm=mp4.with_suffix(".webm")
    rows=records(EP/"frames.jsonl")
    check(src["kind"]==K and len(rows)==src["frames"],"MOVIE_SOURCE")
    keys=set([*src["markers"].values(),*src["events"].values()])
    if not mp4.exists():
        pending=mp4.with_suffix(".building.mp4")
        with av.open(str(pending),"w",format="mp4") as mux,(EP/"frames.mjpg").open("rb") as f:
            rate=src["fps"]
            s=mux.add_stream("libx264",rate=rate)
            s.width=s.height=672
            s.pix_fmt="yuv420p"
            s.time_base=s.codec_context.time_base=Fraction(1,rate)
            s.codec_context.thread_count=2
            s.codec_context.options={"crf":"16","preset":"veryfast","g":"10","bf":"0"}
            for i,r in enumerate(rows):
                a=cv2.imdecode(np.frombuffer(jpeg(f,r),np.uint8),cv2.IMREAD_COLOR)
                pic=cv2.resize(a[4:1059,800:1888],(672,672),interpolation=cv2.INTER_AREA)
                cv2.rectangle(pic,(20,20),(228,53),(49,47,28),-1)
                cv2.putText(pic,"SYNTHETIC_TEST",(32,43),cv2.FONT_HERSHEY_DUPLEX,.67,(180,241,217),1,cv2.LINE_AA)
                if i in keys:
                    check(cv2.imwrite(str(directory/("key-%03d.jpg"%i)),pic),"PNG_WRITE")
                frame=av.VideoFrame.from_ndarray(pic,format="bgr24")
                frame.pts=i
                frame.time_base=Fraction(1,rate)
                for pkt in s.encode(frame):
                    mux.mux(pkt)
            for pkt in s.encode():
                mux.mux(pkt)
        pending.replace(mp4)
    if not webm.exists():
        dst=webm.with_suffix(".partial.webm")
        subprocess.run(["bash",str(ROOT/"scripts/with_ffmpeg.sh"),"auto","ffmpeg","-hide_banner","-loglevel","error",
          "-n","-nostdin","-i",str(mp4),"-an","-c:v","libvpx-vp9","-threads","3","-row-mt","1","-deadline","realtime",
          "-cpu-used","5","-crf","24","-b:v","0","-g","10","-fps_mode","passthrough","-enc_time_base","1:1000",
          "-pix_fmt","yuv420p",str(dst)],check=True)
        dst.replace(webm)
    checks={}
    for dest in [mp4,webm]:
        times=pts(dest)
        diff=max(abs(t-k/src["fps"]) for k,t in enumerate(times))
        check(len(times)==len(rows) and diff<.00051,"TIME_BASE")
        checks[dest.name]=dict(frames=len(times),pts_max_error=diff,bytes=dest.stat().st_size,sha256=sha(dest))
    fresh(directory/"preview.json",dict(**FLAGS,dimension=[672,672],files=checks,axis="decision",keyframes=sorted(keys)))
    print(checks)


if __name__=="__main__":
    preview()
