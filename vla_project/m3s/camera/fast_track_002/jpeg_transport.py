"""在现有文件邮箱架构上，以 JPEG 负载降低共享盘流量。"""
import json
import struct
import time

import cv2
import numpy as np


def publish(path, bgr, **metadata):
    ok, jpeg = cv2.imencode('.jpg', bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
    if not ok:
        raise RuntimeError('JPEG encode failed')
    header = json.dumps(metadata).encode('ascii')
    temporary = path.with_suffix('.tmp')
    with temporary.open('wb') as stream:
        stream.write(struct.pack('!I', len(header)))
        stream.write(header)
        stream.write(jpeg)
    for attempt in range(3):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 2:
                raise
            time.sleep(.002)


def read_packet(path):
    # 先关闭共享盘文件句柄，减少 Windows 替换文件时的争用。
    payload = path.read_bytes()
    if len(payload) < 5:
        raise ValueError('invalid JPEG mailbox')
    length, = struct.unpack_from('!I', payload)
    if not 0 < length <= 4096 or length+4 >= len(payload):
        raise ValueError('invalid JPEG mailbox header')
    metadata = json.loads(payload[4:4+length])
    return payload[4+length:], metadata


def decode_jpeg(jpeg):
    jpeg = np.frombuffer(jpeg, np.uint8)
    frame = cv2.imdecode(jpeg, cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError('invalid JPEG')
    return frame


def receive(path):
    jpeg, metadata = read_packet(path)
    return decode_jpeg(jpeg), metadata
