"""对不支持 H.264 的浏览器补齐全程 VP9。只读取已核验的预览 MP4，不重解原始档案。"""
from pathlib import Path
import shutil
import subprocess

import av

from common import OUT, VLA, read,write,sha,LOCK
from protocol import require, CFG


def pts(path):
    with av.open(str(path)) as reader:
        return [float(f.pts*f.time_base) for f in reader.decode(video=0)]


def main():
    src=OUT/"replay/phone-3fImHJ4k-full.mp4"
    dst=src.with_suffix(".webm")
    require(not dst.exists() and sha(src)==read(src.with_suffix(".json"))["sha256"],"PREVIEW_VERSION")
    require(shutil.disk_usage(OUT).free>CFG["minimum_free_bytes"]+(240<<20),"LOW_DISK")
    tmp=dst.with_suffix(".partial.webm")
    subprocess.run(["bash",str(VLA/"scripts/with_ffmpeg.sh"),"auto","ffmpeg","-hide_banner","-loglevel","error",
        "-n","-nostdin","-i",str(src),"-an","-c:v","libvpx-vp9","-threads","3","-row-mt","1",
        "-deadline","realtime","-cpu-used","6","-crf","31","-b:v","0","-g","20","-fps_mode","passthrough",
        "-enc_time_base","1:1000","-pix_fmt","yuv420p",str(tmp)],check=True)
    a,b=pts(src),pts(tmp)
    delta=max(abs(t-u) for t,u in zip(a,b,strict=True))
    require(delta<.0011 and len(b)==read(src.with_suffix(".json"))["media_frames"],"WEBM_PTS")
    tmp.rename(dst)
    write(dst.with_suffix(".webm.json"),dict(kind="HISTORICAL_PREVIEW",media_frames=len(b),
          source=str(src),sha256=sha(dst),pts_max_error_s=delta,training_eligible=False,**LOCK))
    print(len(b),delta,dst)


if __name__=="__main__":
    main()
