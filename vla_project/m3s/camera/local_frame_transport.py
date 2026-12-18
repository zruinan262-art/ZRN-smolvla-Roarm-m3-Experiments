"""One producer, latest-frame mailbox on a directory shared by Windows and WSL."""
import argparse
import json
from pathlib import Path
import struct
import tempfile
import time

import cv2
import numpy as np

from camera_config import config_arguments,config_from_args
from capture_core import CaptureError,opened_capture,read_frame

MAX_BYTES = 4*1024*1024
MAX_HEADER = 4096


def publish(path, rgb, *, stream_id, sequence, monotonic_ns, wall_ns):
    if (rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3
            or not rgb.size or rgb.nbytes > MAX_BYTES):
        raise ValueError('invalid HWC RGB uint8 frame')
    if not isinstance(stream_id,str) or not stream_id or len(stream_id)>100:
        raise ValueError('invalid stream ID')
    if any(type(n) is not int or n < 0 for n in (sequence,monotonic_ns,wall_ns)):
        raise ValueError('invalid sequence or clock')
    metadata = dict(version=1,shape=rgb.shape,color='RGB',dtype='uint8',stream_id=stream_id,
                    sequence=sequence,monotonic_ns=monotonic_ns,wall_ns=wall_ns)
    header = json.dumps(metadata).encode('ascii')
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.cam-frame-',delete=False) as output:
        temporary = Path(output.name)
    try:
        with temporary.open('wb') as output:
            output.write(struct.pack('!I',len(header)))
            output.write(header)
            output.write(rgb.tobytes())
        for attempt in range(6):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(0.01)
    finally:
        temporary.unlink(missing_ok=True)


def receive(path):
    with Path(path).open('rb') as stream:
        length, = struct.unpack('!I',stream.read(4))
        if not 0 < length <= MAX_HEADER:
            raise ValueError('invalid frame header length')
        metadata = json.loads(stream.read(length))
        shape = metadata['shape']
        if (metadata['version'] != 1 or metadata['color'] != 'RGB' or metadata['dtype'] != 'uint8'
                or not isinstance(shape,list) or len(shape)!=3 or shape[2]!=3
                or any(type(n) is not int or n < 1 for n in shape)):
            raise ValueError('invalid frame metadata')
        size = shape[0]*shape[1]*3
        if size > MAX_BYTES:
            raise ValueError('frame exceeds mailbox limit')
        if any(type(metadata[key]) is not int or metadata[key]<0
               for key in ('sequence','monotonic_ns','wall_ns')):
            raise ValueError('invalid sequence or clock')
        if not isinstance(metadata['stream_id'],str) or not metadata['stream_id']:
            raise ValueError('invalid stream ID')
        data = stream.read(size+1)
        if len(data) != size:
            raise ValueError('frame payload length mismatch')
    return np.frombuffer(data,dtype=np.uint8).reshape(shape).copy(),metadata


def main():
    import uuid
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=('publish','receive'))
    parser.add_argument('mailbox')
    parser.add_argument('--video')
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--frames',type=int,default=1)
    config_arguments(parser)
    args = parser.parse_args()
    if args.operation == 'receive':
        rgb, metadata = receive(args.mailbox)
        print(json.dumps(dict(metadata, receiver_wall_ns=time.time_ns(), pixel=rgb[0,0].tolist())))
        return
    if bool(args.video)==args.live or args.frames<1:
        parser.error('publish requires --video or --live and a positive frame count')
    stream_id = uuid.uuid4().hex
    try:
        with opened_capture(config_from_args(args),args.video) as (capture,_):
            for sequence in range(args.frames):
                frame, stamp = read_frame(capture)
                wall_ns = time.time_ns()
                publish(args.mailbox,cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),stream_id=stream_id,
                        sequence=sequence,monotonic_ns=stamp,wall_ns=wall_ns)
    except (CaptureError, ValueError, OSError) as error:
        parser.exit(2,f'{error}\n')


if __name__ == '__main__':
    main()
