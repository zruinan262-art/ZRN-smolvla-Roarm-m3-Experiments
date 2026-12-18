"""M3S-PHONE-001 本地录像导出。先验证每一帧的哈希，再按原始相机时间生成无声回看文件。"""
import argparse
from datetime import datetime, timezone, timedelta
import fractions
import hashlib
import json
from pathlib import Path
import av
import cv2
import numpy as np

KST = timezone(timedelta(hours=9))
TIME_BASE = fractions.Fraction(1, 1000)


def run(folder, begin, end):
    if end <= begin:
        raise ValueError("empty time interval")
    src = folder/'frames.mjpg'
    spec = json.loads((folder/'session.json').read_text())
    assert spec['camera']=='CAM-001' and spec['resolution']==[1920,1080]
    assert spec['action_adapter']=='LOCKED'
    x, y, width, height = spec['vision_roi']['xywh']
    assert (x,y,width,height)==(416,4,1088,1055)
    cfg = json.loads((folder/'summary.json').read_text())
    name = folder/'review'
    name.mkdir(exist_ok=True)
    output = name/'phone-demo.mp4'
    pending = name/'unverified.mp4'
    if output.exists() or pending.exists():
        raise FileExistsError("review video already exists")
    cv2.setNumThreads(1)
    digest = hashlib.sha256()
    frames = skipped = total_gaps = kept = 0
    start = finish = last_time = last_id = last_kept = None
    max_gap_ns = 0
    with (folder/'frames.jsonl').open() as rows, src.open('rb') as raw, av.open(
            str(pending),'w',options={'movflags':'+faststart'}) as mp4:
        video = mp4.add_stream('libx264', rate=20)
        video.time_base = TIME_BASE
        video.codec_context.time_base = TIME_BASE
        video.width,video.height = width,height+49
        video.pix_fmt='yuv420p'
        video.codec_context.thread_count=3
        video.options={'preset':'veryfast','crf':'20','bf':'0'}
        for line in rows:
            entry=json.loads(line)
            meta=entry['camera']
            stamp=meta['wall_ns']
            seq=meta['sample_sequence']
            if raw.tell()!=entry['offset'] or (last_time is not None and
                    (stamp<=last_time or seq<=last_id)):
                raise ValueError('index or clock invalid')
            missing=0 if last_id is None else seq-last_id-1
            if missing!=entry['skipped_before']:
                raise ValueError('sample gap accounting mismatch')
            frames+=1
            total_gaps+=missing
            last_time,last_id=stamp,seq
            jpeg=raw.read(entry['length'])
            if hashlib.sha256(jpeg).hexdigest()!=entry['sha256']:
                raise ValueError('source digest mismatch')
            digest.update(jpeg)
            if not begin<=stamp<=end:
                continue
            if start is None:
                start=stamp
            else:
                skipped+=seq-last_kept-1
                max_gap_ns=max(max_gap_ns,stamp-finish)
            finish,last_kept=stamp,seq
            frame=cv2.imdecode(np.frombuffer(jpeg,np.uint8),cv2.IMREAD_COLOR)
            if frame.shape != (1080,1920,3):
                raise ValueError('decode mismatch')
            # 只导出本轮工作台选区。原始 1080p 录像保持完整。时间条在画面外。
            mat=np.full((height+49,width,3),(42,34,22),np.uint8)
            mat[:height]=frame[y:y+height,x:x+width]
            when=datetime.fromtimestamp(stamp/1e9,tz=KST).strftime('%H:%M:%S.%f')[:-3]
            cv2.putText(mat,'CAM-001    '+when+'  KST',(18,height+32),cv2.FONT_HERSHEY_SIMPLEX,
                        .73,(249,248,240),1,cv2.LINE_AA)
            cv2.putText(mat,f'FRAME   {seq}',(832,height+32),cv2.FONT_HERSHEY_SIMPLEX,
                        .69,(194,209,128),1,cv2.LINE_AA)
            view=av.VideoFrame.from_ndarray(mat,format='bgr24')
            view.pts=round((stamp-start)/1e6)
            view.time_base=TIME_BASE
            for packet in video.encode(view):
                mp4.mux(packet)
            kept+=1
        for packet in video.encode():
            mp4.mux(packet)
        if raw.read(1) or frames!=cfg['frames'] or total_gaps!=cfg['camera_sample_gaps'] or not kept:
            raise ValueError('session integrity mismatch')
    with av.open(str(pending)) as decoded:
        n=0
        last=-1
        for packet in decoded.demux(video=0):
            if not packet.size:
                continue
            if packet.pts is None or packet.pts<=last:
                raise ValueError('nonmonotone video timestamps')
            last=packet.pts
            n+=1
        if n!=kept or abs(float(last*decoded.streams.video[0].time_base)-(finish-start)/1e9)>.002:
            raise ValueError('incomplete video')
    pending.rename(output)
    data=dict(source_count=frames,sha256_all_source_jpegs=digest.hexdigest(),source_sample_gaps=total_gaps,
              checked_all_individual_hashes=True,review_file=output.name,review_frames=kept,review_sample_gaps=skipped,
              first_camera_wall_ns=start,last_camera_wall_ns=finish,clock='CAM-001 original wall_ns',
              review_duration_seconds=(finish-start)/1e9,largest_kept_interval_ms=max_gap_ns/1e6,
              video_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
              review_resolution=[width,height+49],crop_xywh=[x,y,width,height],
              source_resolution=[1920,1080],robot_commands=0)
    with (name/'video.json').open('x') as file:
        json.dump(data,file,indent=2)
    print(data,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session',type=Path)
    parser.add_argument('--begin',required=True)
    parser.add_argument('--end',required=True)
    args=parser.parse_args()
    def stamp(value):
        ts=datetime.fromisoformat(value)
        if ts.tzinfo is None:
            raise ValueError('explicit time zone required')
        return round(ts.timestamp()*1e9)
    run(args.session,stamp(args.begin),stamp(args.end))
