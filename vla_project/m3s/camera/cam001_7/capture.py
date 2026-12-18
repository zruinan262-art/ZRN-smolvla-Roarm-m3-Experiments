"""Interactive Windows-to-WSL board capture. T train, V validation, Q quit."""
import argparse
import json
from pathlib import Path
import sys
import time
import signal

import cv2
import numpy as np

from target import (MAX_TOTAL, MIN_SHARPNESS, MIN_TRAIN, MIN_VALIDATION,
                    PATTERN, SQUARE_M, corners, quality, repeated_pose)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'fast_track_002'))
from jpeg_transport import receive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session', type=Path)
    parser.add_argument('--min-sharpness', type=float, default=MIN_SHARPNESS)
    parser.add_argument('--size', choices=('1280x720', '1920x1080'), default='1280x720')
    args = parser.parse_args()
    width, height = map(int, args.size.split('x'))
    if not np.isfinite(args.min_sharpness) or args.min_sharpness < 0:
        parser.error('min-sharpness must be finite and nonnegative')
    session = args.session.resolve()
    mailbox = session/'transport/latest-frame.jpgbox'
    cv2.setNumThreads(2)
    window = 'CAM-001.7 | T: train   V: validation   Q: quit'
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window, 1080, 640)
    bins = {'train': set(), 'validation': set()}
    counts = {'train': 0, 'validation': 0}
    saved = set()
    poses = []
    last_key = None
    frame = points = metadata = metrics = None
    updated = last_detection = 0.
    notice = ''
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        while True:
            try:
                stat = mailbox.stat()
                key = stat.st_ino, stat.st_mtime_ns, stat.st_size
                if last_key != key:
                    frame, metadata = receive(mailbox)
                    if frame.shape[:2] != (height, width):
                        raise ValueError(f'CAM-001 must deliver {args.size}')
                    now = time.monotonic()
                    if now - last_detection >= .14:
                        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                        points = corners(gray, live=True)
                        metrics = quality(gray, points) if points is not None else None
                        sample, sample_metadata = frame, metadata
                        last_detection = now
                    last_key = key
                    updated = time.monotonic()
            except FileNotFoundError:
                pass
            stale = time.monotonic()-updated > 2
            reasons = []
            if stale:
                reasons.append('No recent CAM-001 frame')
            if metrics is None:
                reasons.append('All 54 corners required')
            else:
                if metrics['sharpness'] < args.min_sharpness:
                    reasons.append('Blurred')
                if metrics['area'] < .035:
                    reasons.append('Board too small')
                if metrics['margin'] < 8:
                    reasons.append('Corners near image edge')
            if metrics is not None and repeated_pose(points, poses):
                reasons.append('Move board: pose already sampled')
            ready = not reasons
            canvas = frame.copy() if frame is not None else np.zeros((height, width, 3), np.uint8)
            for i in (1, 2):
                cv2.line(canvas, (width*i//3, 0), (width*i//3, height), (80, 80, 80), 1)
                cv2.line(canvas, (0, height*i//3), (width, height*i//3), (80, 80, 80), 1)
            if points is not None:
                cv2.drawChessboardCorners(canvas, PATTERN, points.reshape(-1, 1, 2), True)
            detail = 'Waiting for board' if metrics is None else (
                f"Sharpness {metrics['sharpness']:.0f} | board area {100*metrics['area']:.1f}%")
            coverage = (f"Train {counts['train']} ({len(bins['train'])}/9 cells) | "
                        f"Validation {counts['validation']} ({len(bins['validation'])}/9 cells)")
            lines = [' | '.join(reasons) or 'Ready', detail, coverage, notice]
            for i, line in enumerate(lines):
                y = 27+26*i
                cv2.putText(canvas, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX,
                            .65, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(canvas, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX,
                            .65, (244, 244, 244), 1, cv2.LINE_AA)
            cv2.imshow(window, canvas)
            action = cv2.waitKey(20) & 255
            if action in (27, ord('q'), ord('Q')):
                break
            subset = {ord('t'): 'train', ord('v'): 'validation'}.get(ord(chr(action).lower()) if action < 128 else action)
            if subset is None:
                continue
            if not ready:
                notice = 'Frame not saved: ' + ', '.join(reasons)
                continue
            other = 'validation' if subset == 'train' else 'train'
            if len(poses) >= MAX_TOTAL - max(0, (MIN_VALIDATION if other == 'validation'
                                                else MIN_TRAIN) - counts[other]):
                notice = 'Save to the other set or press Q to finish'
                continue
            identity = sample_metadata['stream_id'], sample_metadata['sequence']
            if identity in saved:
                notice = 'Frame already saved'
                continue
            folder = session/subset
            folder.mkdir(exist_ok=True)
            path = folder/f"{counts[subset]+1:03d}.png"
            ok, data = cv2.imencode('.png', sample, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            if not ok:
                raise OSError('PNG encoding failed')
            with path.open('xb') as stream:
                stream.write(data)
            path.with_suffix('.json').write_text(json.dumps(dict(frame=sample_metadata, quality=metrics, square_size_m=SQUARE_M, resolution=[width, height]), indent=2))
            counts[subset] += 1
            bins[subset].update(metrics['bins'])
            saved.add(identity)
            poses.append(points.copy())
            print(f"Saved {subset}/{path.name}: {counts}", flush=True)
            notice = f'Saved {subset}/{path.name}'
    finally:
        (session/'capture-summary.json').write_text(json.dumps(
            dict(counts=counts, coverage={name: sorted(cells) for name, cells in bins.items()},
                 square_size_m=SQUARE_M, resolution=[width, height]), indent=2))
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
