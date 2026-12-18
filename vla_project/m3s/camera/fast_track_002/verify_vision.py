"""用实拍静态场景的人工像素标注及程序合成运动序列验证视觉。"""
import argparse
import json
from pathlib import Path
import time

import cv2
import numpy as np

from jpeg_transport import receive
from vision import DEFAULT, Tracker, detect, render


def match(rows, truth):
    used = set()
    ids = {}
    for name, (color, x, y, radius) in truth.items():
        choices = [(np.linalg.norm(row['center']-[x, y]), i) for i, row in enumerate(rows)
                   if row['color'] == color and i not in used]
        if choices:
            distance, i = min(choices)
            if distance <= radius:
                used.add(i)
                ids[name] = rows[i]['id']
    return ids, len(truth)-len(used), len(rows)-len(used)


def check(frames, min_area, limits=DEFAULT):
    tracker = Tracker()
    previous = {}
    misses = false_positives = switches = count = 0
    elapsed = []
    labeled = targets = 0
    for frame, timestamp, truth in frames:
        start = time.perf_counter()
        rows = tracker.update(detect(frame, limits, min_area), timestamp, frame.shape)
        marked = render(frame, rows, 20)
        elapsed.append((time.perf_counter()-start)*1000)
        if truth is not None:
            ids, fn, fp = match(rows, truth)
            misses += fn
            false_positives += fp
            switches += sum(name in previous and previous[name] != number for name, number in ids.items())
            previous.update(ids)
            labeled += 1
            targets += len(truth)
        count += 1
    return dict(frames=count, labeled_frames=labeled, labeled_targets=targets, misses=misses, false_positives=false_positives, id_switches=switches,
                processing_ms_p50=float(np.median(elapsed)), processing_ms_p95=float(np.percentile(elapsed, 95))), marked


def synthetic():
    for i in range(100):
        frame = np.full((480, 640, 3), 45, np.uint8)
        truth = {}
        for name, color, center, bgr in [
            ('r1', 'red', (55+4*i, 75), (25, 20, 245)),
            ('r2', 'red', (570-4*i, 170), (30, 15, 230)),
            ('y1', 'yellow', (70+3*i, 260), (20, 238, 250)),
            ('g1', 'green', (480-2*i, 355), (20, 220, 32)),
            ('b1', 'blue', (480-i, 425), (230, 43, 18)),
        ]:
            if name == 'r1' and 40 <= i <= 44:
                # 完全遮挡期间真值只包含仍可见目标。
                continue
            corners = cv2.boxPoints((center, (94, 42), 31))
            cv2.fillConvexPoly(frame, np.rint(corners).astype(np.int32), bgr)
            truth[name] = color, *center, 5
        if i == 0:
            rows = detect(frame, DEFAULT)
            assert len(rows) == 5
            for row in rows:
                assert abs(row['angle']-31) < 2 and 3600 < row['area'] < 4200
        yield frame, i/20, truth


def real_scene(folder):
    # 逐张查看 320x180 缩略图标注可见物体中心，再转换回 720p 像素。
    centers = {
        1: [(151, 64), (74, 95), (96, 157), (78, 34)],
        50: [(170, 41), (69, 69), (98, 145), (84, 13)],
        100: [(168, 44), (70, 68), (96, 144), (83, 14)],
        150: [(166, 45), (68, 68), (95, 146), (82, 12)],
        200: [(164, 44), (68, 69), (92, 145), (80, 13)],
        300: [(196, 49), (98, 65), (118, 128), (114, 13)],
        400: [(202, 82), (99, 96), (125, 168), (114, 29)],
        500: [(191, 83), (102, 104), (126, 169), (111, 42)],
        600: [(183, 83), (95, 104), (121, 169), (103, 42)],
    }
    files = sorted(folder.glob('*.jpgbox'))
    first = None
    for path in files:
        frame, metadata = receive(path)
        if first is None:
            first = metadata['monotonic_ns']
        selected = centers.get(int(path.stem))
        truth = None if selected is None else {
            color: (color, x*4, y*4, 88)
            for color, (x, y) in zip(('red','yellow','blue','green'), selected)
        }
        yield frame, (metadata['monotonic_ns']-first)/1e9, truth


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', type=Path)
    parser.add_argument('--final-profile', action='store_true')
    args = parser.parse_args()
    cv2.setNumThreads(2)
    baseline_report = args.scene/'vision-labeled-verification.json'
    if not args.final_profile:
        synthetic_stats, _ = check(synthetic(), 38)
        baseline, _ = check(real_scene(args.scene), 38)
        tuned, _ = check(real_scene(args.scene), 4608)
        results = dict(synthetic=synthetic_stats, real_baseline=baseline, real_tuned=tuned)
        with baseline_report.open('x') as stream:
            json.dump(results, stream, indent=2)
        print(json.dumps(results, indent=2))
        raise SystemExit
    previous = json.loads(baseline_report.read_text())
    limits = dict(DEFAULT, green=[37, 88, 125, 255, 25, 255])
    tuned, overlay = check(real_scene(args.scene), 4608, limits)
    results = dict(previous, real_scene_profile=tuned)
    print(json.dumps(results, indent=2))
    with (args.scene/'vision-final.json').open('x') as stream:
        json.dump(results, stream, indent=2)
    with (args.scene.parent/'hsv.json').open('x') as stream:
        json.dump(limits, stream, indent=2)
    assert cv2.imwrite(str(args.scene/'vision-final-overlay.jpg'), overlay)
