"""只从 PHONE-001 本机文件生成浏览器画面。没有设备地址、控制接口或网络请求。"""
import argparse
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import time


def latest(p):
    with p.open('rb') as f:
        f.seek(0,2)
        end=f.tell()
        f.seek(max(0,end-16384))
        rows=f.read().splitlines(keepends=True)
    return next(json.loads(row) for row in reversed(rows) if row.endswith(b'\n'))


def read(session):
    import cv2
    import numpy as np
    spec=json.loads((session/'session.json').read_text())
    if (spec['kind']!='PHONE_OBSERVATION' or spec['camera']!='CAM-001'
            or spec['vision_roi']['xywh']!=[416,4,1088,1055] or spec['action_adapter']!='LOCKED'):
        raise ValueError('unexpected session')
    row=latest(session/'states.jsonl')
    f=latest(session/'frames.jsonl')
    with (session/'frames.mjpg').open('rb') as video:
        video.seek(f['offset'])
        data=video.read(f['length'])
    if hashlib.sha256(data).hexdigest()!=f['sha256']:
        raise ValueError('frame mismatch')
    mat=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
    if mat.shape!=(1080,1920,3):
        raise ValueError('frame size')
    pic=cv2.resize(mat[4:1059,416:1504],(544,528),interpolation=cv2.INTER_AREA)
    ok,encoded=cv2.imencode('.jpg',pic,[cv2.IMWRITE_JPEG_QUALITY,84])
    if not ok:
        raise ValueError('JPEG')
    q=[round(math.degrees(x),2) for x in row['positions_rad']]
    q[-1]=round(180-q[-1],2)
    return dict(q=q,state=row['host_wall_ns']//1000000,frame=f['camera']['wall_ns']//1000000,
                sample=f['camera']['sample_sequence'],ended=(session/'summary.json').exists(),
                alarm=bool(row['overcurrent'] or row['overtemperature'] or row['voltage_alarm']),
                pic='data:image/jpeg;base64,'+base64.b64encode(encoded).decode('ascii'))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('session',type=Path)
    args=ap.parse_args()
    folder=args.session/'display'
    folder.mkdir(exist_ok=True)
    (folder/'index.html').write_bytes(Path(__file__).with_name('feedback.html').read_bytes())
    print(folder/'index.html',flush=True)
    stale=time.monotonic()
    last=None
    while True:
        try:
            snap=read(args.session)
            if snap['sample']!=last:
                last=snap['sample']
                stale=time.monotonic()
            tmp=folder/'received.tmp'
            tmp.write_text('show('+json.dumps(snap,allow_nan=False)+')',encoding='ascii')
            tmp.replace(folder/'received.js')
            if snap['ended'] or snap['alarm']:
                return
        except (OSError,ValueError,StopIteration):
            pass
        if time.monotonic()-stale>5:
            return
        time.sleep(.33)


if __name__=='__main__':
    main()
