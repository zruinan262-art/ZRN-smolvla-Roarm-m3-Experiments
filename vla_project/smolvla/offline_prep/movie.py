"""001.5 补齐历史剪辑未包含的全时段预览，保留原时间戳，长缺口用独立提示片遮断。"""
from __future__ import annotations
from fractions import Fraction
from pathlib import Path
import shutil
import uuid

import av
import cv2
import numpy as np

from common import OUT, DEMO, NS, LOCK, read, records, write, sha, jpeg
from protocol import require, CFG


def main():
    dst=OUT/"replay/phone-3fImHJ4k-full.mp4"
    proof=dst.with_suffix(".json")
    require(not dst.exists() and not proof.exists(),"MOVIE_EXISTS")
    rows=records(DEMO/"frames.jsonl")
    require(shutil.disk_usage(OUT).free>CFG["minimum_free_bytes"]+(500<<20),"LOW_DISK")
    cv2.setNumThreads(1)
    file=dst.with_suffix("."+uuid.uuid4().hex[:6]+".partial.mp4")
    av.logging.set_level(av.logging.ERROR)
    ticks=Fraction(1,10000)
    stamps=[]
    gaps=[]
    gap_banner=np.full((360,640,3),(37,42,46),dtype=np.uint8)
    cv2.putText(gap_banner,"CAM-001  /  GAP",(160,173),cv2.FONT_HERSHEY_SIMPLEX,1,(140,210,255),2)
    cv2.putText(gap_banner,"No recorded image",(190,214),cv2.FONT_HERSHEY_SIMPLEX,.75,(210,220,219),1)
    with av.open(str(file),mode="w",format="mp4") as mux, (DEMO/"frames.mjpg").open("rb") as src:
        stream=mux.add_stream("libx264",rate=20)
        stream.width,stream.height=640,360
        stream.pix_fmt="yuv420p"
        stream.time_base=stream.codec_context.time_base=ticks
        stream.codec_context.thread_count=3
        stream.codec_context.options={"crf":"20","preset":"veryfast","g":"20","bf":"0"}
        def send(image,t):
            f=av.VideoFrame.from_ndarray(image,format="bgr24")
            f.time_base=ticks
            f.pts=t
            for packet in stream.encode(f):
                mux.mux(packet)
            stamps.append(t)
        origin=rows[0]["camera"]["monotonic_ns"]
        for n,r in enumerate(rows):
            t=round((r["camera"]["monotonic_ns"]-origin)/100000)
            if n and (r["skipped_before"] and t-stamps[-1]>650 or t-stamps[-1]>1200):
                gap=stamps[-1]+500
                gaps.append([gap/10000,t/10000])
                send(gap_banner,gap)
            raw=cv2.imdecode(np.frombuffer(jpeg(src,r),np.uint8),cv2.IMREAD_REDUCED_COLOR_2)
            require(raw is not None,"BAD_IMAGE")
            send(cv2.resize(raw,(640,360),interpolation=cv2.INTER_AREA),t)
            if n%2000==0:
                print("PREVIEW",n,flush=True)
        for packet in stream.encode():
            mux.mux(packet)
    with av.open(str(file)) as reader:
        times=[round(float(f.pts*f.time_base)*10000) for f in reader.decode(video=0)]
        require(times==stamps,"MOVIE_TIMESTAMPS")
    file.rename(dst)
    write(proof,dict(source=DEMO.name,kind="HISTORICAL_PREVIEW",original_frames=len(rows),gap_slates=gaps,
                     media_frames=len(stamps),duration_to_last_s=stamps[-1]/10000,resolution=[640,360],
                     time_base="camera monotonic, rounded to 0.1 ms",timestamps_readback=True,
                     sha256=sha(dst),training_eligible=False,**LOCK))
    print(dst, len(stamps), flush=True)


if __name__=="__main__":
    main()
