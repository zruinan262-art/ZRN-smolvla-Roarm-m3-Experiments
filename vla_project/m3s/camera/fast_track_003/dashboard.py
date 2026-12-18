"""CAM-001 live transport monitor and recording controls."""
import argparse
from collections import deque
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
import time

import cv2
import numpy as np

from capture_store import Capture, ROOT
from tracking import Tracker

camera_dir = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(camera_dir), str(camera_dir/'fast_track_002')]
from camera_geometry import CameraGeometry, MODES, SIZE
from roi import RawROI, load_roi, save_roi
from jpeg_transport import decode_jpeg, read_packet
from vision import DEFAULT, OUTPUT, detect, render


class StreamStats:
    def __init__(self):
        self.stream = None
        self.sequence = None
        self.received = self.missing = 0
        self.times = deque(maxlen=61)

    def update(self, meta, now):
        stream, sequence = meta['stream_id'], meta.get('sample_sequence')
        if stream != self.stream:
            self.stream, self.sequence = stream, None
            self.received = self.missing = 0
            self.times.clear()
        if sequence is not None and self.sequence is not None:
            self.missing += max(0, sequence-self.sequence-1)
        self.sequence = sequence
        self.received += 1
        self.times.append(now)

    def fps(self):
        return (len(self.times)-1)/(self.times[-1]-self.times[0]) if len(self.times) > 1 else 0.


def line(canvas, text, position):
    cv2.putText(canvas, text, position, cv2.FONT_HERSHEY_SIMPLEX, .60, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(canvas, text, position, cv2.FONT_HERSHEY_SIMPLEX, .60, (245, 245, 245), 1, cv2.LINE_AA)


class ROISelection:
    def __init__(self, path):
        self.path = path
        self.roi = None
        self.source_size = None
        self.start = self.cursor = None
        self.cropped = False
        self.notice = ''
        if path.exists():
            self.reload()

    def reload(self):
        try:
            self.roi = load_roi(self.path)
            self.notice = 'ROI loaded'
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.notice = f'ROI load failed: {error}'

    def active(self):
        return self.roi if self.roi and self.roi.source_size == self.source_size else None

    def mouse(self, event, x, y, flags, _):
        if self.source_size is None:
            return
        limit_x, limit_y = (v-1 for v in self.source_size)
        point = (max(0, min(x, limit_x)), max(0, min(y, limit_y)))
        if event == cv2.EVENT_LBUTTONDOWN:
            self.start = self.cursor = point
        elif self.start is not None and event in (cv2.EVENT_MOUSEMOVE, cv2.EVENT_LBUTTONUP):
            self.cursor = point
            if event == cv2.EVENT_LBUTTONUP:
                x0, y0 = np.minimum(self.start, point).tolist()
                x1, y1 = np.maximum(self.start, point).tolist()
                self.start = self.cursor = None
                if min(x1-x0+1, y1-y0+1) < 64:
                    self.notice = 'ROI must be at least 64 x 64 pixels'
                    return
                self.roi = RawROI(self.source_size, (x0, y0, x1-x0+1, y1-y0+1))
                self.notice = 'ROI selected | W saves'

    def outline(self, frame):
        roi = self.active()
        if roi is None and self.start is None:
            return frame
        image = frame.copy()
        if roi:
            x, y, w, h = roi.xywh
            cv2.rectangle(image, (x, y), (x+w-1, y+h-1), (0, 255, 255), 2)
        if self.start is not None:
            cv2.rectangle(image, self.start, self.cursor, (0, 220, 0), 2)
        return image

    def hotkey(self, key):
        if key == ord('c'):
            self.cropped = not self.cropped
        elif key == ord('l'):
            self.reload()
        elif key == ord('x'):
            self.roi = None
            self.cropped = False
            self.notice = 'ROI reset | W saves reset'
        elif key == ord('w'):
            if self.roi and not self.active():
                self.notice = 'ROI profile is for a different source resolution'
                return
            try:
                save_roi(self.path, self.roi)
                self.notice = 'ROI saved'
            except OSError as error:
                self.notice = f'ROI save failed: {error}'



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument('--mailbox', type=Path)
    sources.add_argument('--frames', type=Path)
    parser.add_argument('--output-root', type=Path, default=ROOT)
    parser.add_argument('--mode', choices=MODES, default='pinhole')
    args = parser.parse_args()
    root = args.output_root.resolve()
    if not root.is_relative_to(ROOT.resolve()):
        parser.error('output must be inside CAM-FAST-TRACK-003 on F:')
    source = args.mailbox or args.frames
    if not source.resolve().is_relative_to(ROOT.parents[1]):
        parser.error('CAM-001 source must be on F:')
    profile = OUTPUT/'hsv.json'
    original = json.loads(profile.read_text()) if profile.exists() else DEFAULT
    limits = {k: list(v) for k,v in original.items()}
    limits['red'] = [162,10,105,255,35,255]
    config = root/'hsv.json'
    if config.exists():
        limits = json.loads(config.read_text())
    cv2.setNumThreads(2)
    names = ['CAM-001 Original', 'CAM-001 Vision', 'CAM-001 HSV']
    for name in names:
        cv2.namedWindow(name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(name, 880 if name != names[2] else 550, 510)
    selection = ROISelection(root/'roi.json')
    cv2.setMouseCallback(names[0], selection.mouse)
    labels = ['H min','H max','S min','S max','V min','V max']
    selector = 'Color: 0 red 1 yellow 2 blue 3 green'
    cv2.createTrackbar(selector, names[2], 0, 3, lambda _: None)
    for label, limit, initial in zip(labels,[179,179,255,255,255,255],limits['red']):
        cv2.createTrackbar(label, names[2], initial, limit, lambda _: None)
    file_iter = iter(sorted(args.frames.glob('*.jpgbox'))) if args.frames else iter(())
    last_key = None
    tracker, stats = Tracker(), StreamStats()
    record = photos = None
    geometry = CameraGeometry()
    requested_mode = args.mode
    mode = 'raw'
    notice = (f'{requested_mode} calibration unavailable; using raw'
              if requested_mode != 'raw' and requested_mode not in geometry.models else '')
    frame = jpeg = meta = processed = None
    rows, selected, active_roi = [], 0, None
    updated, next_disk_check, remaining = 0., 0., 0.
    try:
        while True:
            start = time.monotonic()
            choice = cv2.getTrackbarPos(selector, names[2])
            if choice < 0:
                break
            color = list(DEFAULT)[choice]
            if choice != selected:
                selected = choice
                for label, value in zip(labels, limits[color]):
                    cv2.setTrackbarPos(label, names[2], value)
            controls = [cv2.getTrackbarPos(label, names[2]) for label in labels]
            changed = controls != limits[color]
            limits[color] = controls
            packet = next(file_iter, None)
            if args.mailbox:
                try:
                    stat = args.mailbox.stat()
                    key = stat.st_ino, stat.st_mtime_ns, stat.st_size
                    if key != last_key:
                        packet = args.mailbox
                except FileNotFoundError:
                    pass
            pulled = False
            if packet:
                try:
                    new_jpeg, new_meta = read_packet(packet)
                    if meta is None or (new_meta['stream_id'], new_meta['sequence']) != (meta['stream_id'], meta['sequence']):
                        new_frame = decode_jpeg(new_jpeg)
                        if stats.stream != new_meta['stream_id']:
                            tracker = Tracker()
                        frame, jpeg, meta = new_frame, new_jpeg, new_meta
                        if selection.source_size != frame.shape[1::-1]:
                            selection.source_size = frame.shape[1::-1]
                            selection.start = selection.cursor = None
                        updated = time.monotonic()
                        stats.update(meta, updated)
                        pulled = True
                    if args.mailbox:
                        last_key = key
                except (OSError, ValueError, cv2.error) as error:
                    notice = f'Frame read error: {error}'
            roi = selection.active()
            next_mode = (requested_mode if roi is None and frame is not None and
                         frame.shape[:2] == SIZE[::-1] and requested_mode in geometry.models else 'raw')
            switched = next_mode != mode or roi != active_roi
            if switched:
                tracker = Tracker()
                mode, active_roi = next_mode, roi
            if frame is not None and (pulled or switched):
                processed = roi.apply(frame) if roi else geometry.image(frame, mode)
            if processed is not None and (pulled or changed or switched):
                # 沿用原先按全幅归一化的阈值，避免仅因裁剪降低目标面积门槛。
                reference_area = frame.shape[0]*frame.shape[1]
                detections = detect(processed, limits, .0035*reference_area)
                detections = [row for row in detections if row['color'] == 'red' or
                              row['area'] >= .005*reference_area]
                rows = tracker.update(detections, meta['monotonic_ns']/1e9, processed.shape)
            processing = geometry.metadata(mode) if frame is not None and frame.shape[1::-1] == SIZE else {
                'image_processing_mode': 'raw', 'preview_processing_mode': 'raw',
                'calibration_version': None, 'calibration_resolution': None, 'calibration_sha256': {}}
            if roi:
                processing['preview_roi'] = roi.descriptor()
            now = time.monotonic()
            if now >= next_disk_check:
                remaining = shutil.disk_usage(ROOT.parents[1]).free
                next_disk_check = now+2
            if pulled and record:
                try:
                    record.save(jpeg, meta, frame.shape, processing)
                except (OSError, ValueError) as error:
                    notice = f'Recording stopped: {error}'
                    record = None
            stale = now-updated > 2
            canvas = render(processed, rows, stats.fps() if not stale else 0.) if frame is not None else np.zeros((720,1280,3),np.uint8)
            if frame is not None:
                cv2.imshow(names[0], selection.outline(frame))
            if roi and not selection.cropped:
                full_canvas = frame.copy()
                x, y, w, h = roi.xywh
                full_canvas[y:y+h, x:x+w] = canvas
                cv2.rectangle(full_canvas, (x, y), (x+w-1, y+h-1), (0, 255, 255), 2)
                canvas = full_canvas
            stamp = datetime.fromtimestamp(meta['wall_ns']/1e9, timezone.utc).isoformat(timespec='milliseconds') if meta else '--'
            gaps = str(stats.missing) if stats.sequence is not None else 'n/a'
            lines = [f'RX {stats.received} | sample gaps {gaps} | F: {remaining/2**30:.1f} GiB free',
                     f'Capture UTC {stamp} | '+('STALE' if stale else 'LIVE' if args.mailbox else 'REPLAY'),
                     f'P photo | R record/stop | S save HSV | Q quit   '+(f'REC {record.count}' if record else 'IDLE'),
                     f'1 Raw | 2 Pinhole | 3 Fisheye | Vision: {mode} | Saved JPEG: raw',
                     'Drag ROI on Original | C crop/full | W save | L reload | X reset',
                     (f'ROI {roi.xywh} | ' if roi else
                      'ROI resolution mismatch | ' if selection.roi else '') + (selection.notice or notice)]
            if canvas.shape[0] < 180 or canvas.shape[1] < 700:
                canvas = cv2.copyMakeBorder(canvas, 0, max(0, 180-canvas.shape[0]), 0,
                                            max(0, 700-canvas.shape[1]), cv2.BORDER_CONSTANT)
            for i,label in enumerate(lines):
                line(canvas,label,(10,canvas.shape[0]-135+23*i))
            cv2.imshow(names[1], canvas)
            delay = max(1, 50-round(1000*(time.monotonic()-start))) if args.frames and packet else 12
            key = cv2.waitKey(delay) & 255
            if key in (27,ord('q')):
                break
            selection.hotkey(key)
            if key in (ord('1'), ord('2'), ord('3')):
                requested = MODES[key - ord('1')]
                if requested == 'raw' or (requested in geometry.models and
                                          frame is not None and frame.shape[:2] == SIZE[::-1]):
                    requested_mode = requested
                    notice = ''
                    if roi and requested != 'raw':
                        selection.notice = 'Reset ROI with X to use calibrated preview'
                else:
                    selection.notice = ''
                    notice = f'{requested} calibration unavailable for this frame'
            if key == ord('s'):
                root.mkdir(parents=True, exist_ok=True)
                tmp = config.with_suffix('.tmp')
                tmp.write_text(json.dumps(limits, indent=2), encoding='utf-8')
                tmp.replace(config)
                notice = 'HSV configuration saved'
            if key == ord('r'):
                if record:
                    notice = f'Saved {record.count} frames in {record.path.name}'
                    record = None
                elif args.mailbox and not stale and frame is not None:
                    try:
                        record = Capture(root,'record')
                        record.save(jpeg, meta, frame.shape, processing)
                        notice = f'Recording {record.path.name}'
                    except (OSError, ValueError) as error:
                        notice = f'Recording error: {error}'
                        record = None
                else:
                    notice = 'Recording requires an active live source'
            if key == ord('p') and frame is not None and not stale:
                try:
                    if photos is None:
                        photos = Capture(root,'photo')
                    index = photos.save(jpeg, meta, frame.shape, processing)
                    notice = f'Photo saved: {photos.path.name}/{index:06d}'
                except (OSError, ValueError) as error:
                    notice = f'Photo error: {error}'
    finally:
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
