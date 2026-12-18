"""Shared OpenCV capture, timing and deterministic release."""
import argparse
from contextlib import contextmanager
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
import sys
import time

import cv2
import numpy as np

from camera_config import config_arguments, config_from_args


class CaptureError(RuntimeError):
    pass


@contextmanager
def opened_capture(config, video=None, factory=cv2.VideoCapture):
    if video is not None:
        path = Path(video)
        if not path.is_file():
            raise CaptureError('video source must be a regular file')
        capture = factory(str(path.resolve()))
    else:
        backend = config.backend
        if backend == 'auto':
            backend = 'dshow' if sys.platform == 'win32' else 'v4l2'
        api = {'dshow':cv2.CAP_DSHOW,'msmf':cv2.CAP_MSMF,'v4l2':cv2.CAP_V4L2}[backend]
        capture = factory(config.device, api)
    try:
        if not capture.isOpened():
            raise CaptureError('source could not be opened')
        settings = {}
        if video is None:
            pixel_format = config.pixel_format
            if pixel_format == 'YUV':
                pixel_format = 'YUY2' if sys.platform == 'win32' else 'YUYV'
            for label, key, value in (
                ('fourcc', cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*pixel_format)),
                ('width', cv2.CAP_PROP_FRAME_WIDTH, config.width),
                ('height', cv2.CAP_PROP_FRAME_HEIGHT, config.height),
                ('fps', cv2.CAP_PROP_FPS, config.fps),
            ):
                settings[label] = bool(capture.set(key,value))
        yield capture, settings
    finally:
        capture.release()


def negotiated(capture):
    code = int(capture.get(cv2.CAP_PROP_FOURCC))
    return dict(backend=capture.getBackendName(), width=int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
                height=int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)), fps=capture.get(cv2.CAP_PROP_FPS),
                fourcc=''.join(chr((code >> shift) & 255) for shift in (0,8,16,24)).rstrip('\0'))


def read_frame(capture):
    ok, frame = capture.read()
    clock = time.monotonic_ns()
    if not ok or frame is None:
        raise CaptureError('frame read failed: end of video, device stall or disconnect')
    if frame.dtype != np.uint8 or frame.ndim != 3 or frame.shape[2] != 3:
        raise CaptureError('expected decoded HWC uint8 BGR')
    return frame, clock


def timing(records, fps, clock):
    times = [r[clock] for r in records if r[clock] is not None]
    gaps = [end-start for start,end in zip(times,times[1:])]
    interval = 1e9/fps if fps > 0 else None
    return dict(count=len(times), non_increasing=sum(gap<=0 for gap in gaps),
                fps=(len(gaps)*1e9/(times[-1]-times[0]) if gaps and times[-1]>times[0] else None),
                median_gap_ms=median(gaps)/1e6 if gaps else None,
                estimated_missing_frames=sum(max(0,round(gap/interval)-1) for gap in gaps if gap>interval*1.5)
                if interval is not None and gaps else None)


def run(operation, args):
    config = config_from_args(args)
    if args.frames < 1:
        raise ValueError('--frames must be positive')
    if operation == 'capture' and bool(args.image) == bool(args.record):
        raise ValueError('capture requires exactly one output, --image or --record')
    if args.record and Path(args.record).suffix.lower() != '.avi':
        raise ValueError('MJPG recording requires an .avi output')
    if args.image and Path(args.image).suffix.lower() != '.png':
        raise ValueError('single-frame capture requires a .png output')
    outputs = [Path(p) for p in (args.image,args.record,args.log) if p]
    if len({p.resolve() for p in outputs}) != len(outputs) or any(p.exists() for p in outputs):
        raise ValueError('outputs must use distinct new paths')
    records = []
    writer = None
    metadata = {}
    count = 1 if operation == 'check' or args.image else args.frames
    try:
        with opened_capture(config,args.video) as (source,settings):
            metadata.update(requested=asdict(config), negotiated=negotiated(source), property_set=settings)
            for index in range(count):
                frame, received = read_frame(source)
                pts = source.get(cv2.CAP_PROP_POS_MSEC) if args.video else None
                records.append(dict(frame_index=index, received_ns=received,
                                    video_pts_ns=round(pts*1e6) if pts is not None and np.isfinite(pts) and pts>=0 else None))
                metadata['decoded_shape'] = list(frame.shape)
                rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB) if args.rgb else frame
                if args.rgb:
                    metadata['rgb_sample'] = rgb[0,0].tolist()
                if args.image and not cv2.imwrite(args.image,frame):
                    raise CaptureError('PNG write failed')
                if args.record:
                    if writer is None:
                        height,width = frame.shape[:2]
                        fps = metadata['negotiated']['fps'] or config.fps
                        writer = cv2.VideoWriter(args.record,cv2.VideoWriter_fourcc(*'MJPG'),fps,(width,height))
                        if not writer.isOpened():
                            raise CaptureError('AVI writer failed to open')
                    if frame.shape[:2] != (height,width):
                        raise CaptureError('frame dimensions changed during recording')
                    writer.write(frame)
                if operation == 'preview' and not args.headless:
                    cv2.imshow('CAM-001',frame)
                    if cv2.waitKey(1) & 255 in (27,ord('q')):
                        break
    except (CaptureError, cv2.error) as error:
        metadata['error'] = str(error)
    finally:
        if writer is not None:
            writer.release()
        if operation == 'preview' and not args.headless:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass
    metadata['records'] = records
    session_fps = metadata.get('negotiated',{}).get('fps') or config.fps
    metadata['arrival'] = timing(records,0 if args.video else session_fps,'received_ns')
    metadata['source_timeline'] = timing(records,session_fps,'video_pts_ns')
    result = json.dumps(metadata,indent=2,allow_nan=False)
    if args.log:
        with open(args.log,'x',encoding='utf-8') as output:
            output.write(result+'\n')
    print(result)
    return 2 if 'error' in metadata else 0


def capture_cli(operation):
    parser = argparse.ArgumentParser(description=f'CAM-001 {operation}')
    config_arguments(parser)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--video',help='offline regular video file')
    group.add_argument('--live',action='store_true',help='explicitly open the selected real camera')
    parser.add_argument('--frames',type=int,default=300 if operation=='stability' else 30)
    parser.add_argument('--log',help='new JSON log path')
    parser.add_argument('--rgb',action='store_true',help='convert BGR to RGB and report a sample')
    if operation == 'preview':
        parser.add_argument('--headless',action='store_true',help='decode and report without a window')
    if operation == 'capture':
        parser.add_argument('--image')
        parser.add_argument('--record')
    else:
        parser.set_defaults(image=None,record=None)
    try:
        return run(operation,parser.parse_args())
    except (ValueError, TypeError, OSError) as error:
        parser.exit(2,f'{error}\n')
