"""Consume numbered CAM-001 packets, measure vision continuity outside the GUI."""
from collections import Counter
import json
from pathlib import Path
import sys
import time

import cv2
import numpy as np

from capture_store import ROOT
from tracking import Tracker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'fast_track_002'))
from jpeg_transport import decode_jpeg, read_packet
from vision import OUTPUT, detect


def main(folder):
    if not folder.resolve().is_relative_to(ROOT):
        raise ValueError('stability input and output must be inside CAM-FAST-TRACK-003')
    cv2.setNumThreads(2)
    limits = json.loads((OUTPUT/'hsv.json').read_text())
    limits['red'] = [162,10,105,255,35,255]
    tracker = Tracker()
    counts = Counter()
    colors = Counter()
    minutes = Counter()
    durations = []
    first = last = None
    result = None
    deadline = time.monotonic()+730
    finish_file = folder/'720p-20Hz.result.json'
    sequence = 1
    while time.monotonic() < deadline:
        if not result and finish_file.is_file():
            result = json.loads(finish_file.read_text())
        if result and sequence > result['offered']:
            break
        packet = folder/f'{sequence:06d}.jpgbox'
        if not packet.is_file():
            if result or (folder/f'{sequence+1:06d}.jpgbox').is_file():
                counts['absent'] += 1
                sequence += 1
            else:
                time.sleep(.012)
            continue
        begin = time.perf_counter_ns()
        try:
            jpeg, meta = read_packet(packet)
            frame = decode_jpeg(jpeg)
            if frame.shape != (720,1280,3) or meta.get('sample_sequence') != sequence:
                raise ValueError('unexpected geometry or index')
            stamp = meta['monotonic_ns']
            first = stamp if first is None else first
            if last is not None and stamp <= last:
                raise ValueError('nonmonotonic camera time')
            last = stamp
            area = frame.shape[0]*frame.shape[1]
            detections = detect(frame, limits, .0035*area)
            filtered = [row for row in detections if row['color']=='red' or row['area'] >= .005*area]
            rows = tracker.update(filtered, stamp/1e9, frame.shape)
            colors.update(row['color'] for row in rows)
            counts['exactly_two_red'] += sum(row['color']=='red' for row in rows)==2
            counts['processed'] += 1
            minutes[(stamp-first)//60_000_000_000] += 1
            durations.append((time.perf_counter_ns()-begin)/1e6)
        except (OSError, ValueError, cv2.error) as error:
            counts['errors'] += 1
            print(sequence, error, flush=True)
        sequence += 1
        if sequence % 1000 == 1:
            print(f'processed {counts["processed"]} indexed packets', flush=True)
    report = dict(provenance='REAL_CAM001_MJPG_VIA_NUMBERED_JPEG',
                  red_thresholds=limits['red'], red_min_area_fraction=.0035,
                  completed=result is not None and sequence > result['offered'],
                  total_processed=counts['processed'], missing_files=counts['absent'],
                  errors=counts['errors'], exactly_two_red=counts['exactly_two_red'],
                  detections_by_color=colors, processed_per_minute=minutes,
                  duration_camera_s=(last-first)/1e9 if last is not None else None,
                  read_decode_detect_track_ms=dict(
                      p50=float(np.percentile(durations,50)),p95=float(np.percentile(durations,95)),
                      p99=float(np.percentile(durations,99))) if durations else None)
    with (folder/'vision-stability.json').open('x', encoding='utf-8') as file:
        json.dump(report,file,indent=2)
    print(json.dumps(report,indent=2),flush=True)
    return 0 if report['completed'] and not report['errors'] else 2


if __name__ == '__main__':
    raise SystemExit(main(Path(sys.argv[1])))
