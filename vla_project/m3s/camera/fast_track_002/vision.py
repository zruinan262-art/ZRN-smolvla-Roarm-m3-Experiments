"""CAM-001 像素检测、短时多目标追踪与 OpenCV 实时界面。"""
import argparse
import json
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

CAM = Path('/mnt/f/VLA_Resources/Camera/CAM-001')
OUTPUT = CAM / 'Outputs/CAM-FAST-TRACK-002'
# 沿用 Demo V1 红蓝阈值、掩膜开运算及轮廓矩中心。
DEFAULT = {'red': [170, 10, 105, 255, 55, 255],
           'yellow': [20, 36, 105, 255, 55, 255],
           'blue': [100, 132, 105, 255, 55, 255],
           'green': [37, 88, 105, 255, 55, 255]}
KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
COLORS = {'red': (60, 70, 255), 'yellow': (50, 225, 255),
          'blue': (255, 160, 70), 'green': (80, 220, 70)}


def detect(bgr, limits, min_area=38):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    rows = []
    for color, (h0, h1, s0, s1, v0, v1) in limits.items():
        bands = [(h0, h1)] if h0 <= h1 else [(h0, 179), (0, h1)]
        mask = np.zeros(hsv.shape[:2], np.uint8)
        for low, high in bands:
            mask |= cv2.inRange(hsv, (low, s0, v0), (high, s1, v1))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, KERNEL)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area:
                continue
            moments = cv2.moments(contour)
            center = np.array([moments['m10'], moments['m01']]) / moments['m00']
            rect = cv2.minAreaRect(contour)
            a, b = rect[1]
            # 以图像 x 轴为基准，取长轴方向。近圆、近方目标不报告方向。
            angle = ((rect[2] + (90 if b > a else 0)) % 180
                     if max(a, b) > 1.1 * min(a, b) else None)
            rows.append(dict(color=color, area=area, center=center,
                             bbox=cv2.boundingRect(contour), angle=angle, contour=contour))
    return rows


class Tracker:
    def __init__(self):
        self.tracks = {}
        self.next_id = 1

    def update(self, rows, now, image_shape):
        # 短遮挡保留轨迹，以速度预测位置，再按颜色做一对一最小总距离匹配。
        self.tracks = {key: state for key, state in self.tracks.items() if now-state[2] <= .45}
        ids = list(self.tracks)
        gate = .12 * np.hypot(*image_shape[:2])
        costs = np.full((len(ids), len(rows)), 1e6)
        for i, key in enumerate(ids):
            old, velocity, stamp = self.tracks[key]
            prediction = old['center'] + velocity * (now-stamp)
            for j, row in enumerate(rows):
                if old['color'] == row['color']:
                    distance = np.linalg.norm(prediction-row['center'])
                    if distance <= gate:
                        costs[i, j] = distance
        for i, j in zip(*linear_sum_assignment(costs)):
            if costs[i, j] < 1e6:
                rows[j]['id'] = ids[i]
        for row in rows:
            velocity = np.zeros(2)
            if 'id' in row:
                old, previous, stamp = self.tracks[row['id']]
                elapsed = now - stamp
                if elapsed > 0:
                    velocity = .5*previous + .5*(row['center']-old['center'])/elapsed
            else:
                row['id'] = self.next_id
                self.next_id += 1
            state = {'center': row['center'], 'color': row['color']}
            self.tracks[row['id']] = (state, velocity, now)
        return rows


def render(frame, rows, fps):
    marked = frame.copy()
    for row in rows:
        color = COLORS[row['color']]
        x, y, w, h = row['bbox']
        u, v = map(round, row['center'])
        cv2.drawContours(marked, [row['contour']], -1, color, 2)
        cv2.rectangle(marked, (x, y), (x+w-1, y+h-1), color, 1)
        cv2.drawMarker(marked, (u, v), color)
        angle = '--' if row['angle'] is None else f"{row['angle']:.0f}"
        label = f"#{row['id']} {row['color']} ({u},{v}) {row['area']:.0f}px2 {angle}deg"
        cv2.putText(marked, label, (x, max(36, y-5)), cv2.FONT_HERSHEY_SIMPLEX,
                    .45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(marked, f'{fps:.1f} FPS   {len(rows)} objects', (8, 22),
                cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 2)
    return marked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--mailbox', type=Path)
    source.add_argument('--frames', type=Path, help='numbered JPEG capture directory')
    source.add_argument('--video', type=Path)
    source.add_argument('--image', type=Path)
    parser.add_argument('--min-area-fraction', type=float, default=.005)
    parser.add_argument('--config', type=Path, default=OUTPUT/'hsv.json')
    args = parser.parse_args()
    if not 0 < args.min_area_fraction < 1:
        parser.error('min-area-fraction 须在 0 与 1 之间')
    args.config = args.config.resolve()
    if not args.config.is_relative_to(CAM):
        parser.error('HSV 文件须位于 CAM-001 目录')
    limits = json.loads(args.config.read_text()) if args.config.exists() else {key: values[:] for key, values in DEFAULT.items()}
    limits = {key: limits[key] for key in DEFAULT}
    cv2.setNumThreads(2)
    window = 'Vision | Q quit, S save HSV'
    controls = 'HSV thresholds'
    raw = 'Original'
    for name in (window, controls, raw):
        cv2.namedWindow(name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(controls, 600, 650)
    for name in (window, raw):
        cv2.resizeWindow(name, 640, 390)
    labels = ['H min', 'H max', 'S min', 'S max', 'V min', 'V max']
    cv2.createTrackbar('Color 0 red 1 yellow 2 blue 3 green', controls, 0, 3, lambda _: None)
    for label, maximum, initial in zip(labels, [179, 179, 255, 255, 255, 255], limits['red']):
        cv2.createTrackbar(label, controls, initial, maximum, lambda _: None)
    video = cv2.VideoCapture(str(args.video)) if args.video else None
    frame = cv2.imread(str(args.image)) if args.image else None
    if args.image and frame is None or video is not None and not video.isOpened():
        parser.error('图像或视频无法打开')
    if args.mailbox and args.mailbox.suffix != ".jpgbox":
        from sys import path
        path.insert(0, str(CAM/'Software/tools'))
        import local_frame_transport as mailbox
        mailbox.MAX_BYTES = 8 * 1024 * 1024
    files = iter(sorted(args.frames.glob("*.jpgbox"))) if args.frames else iter(())
    selected = 0
    last_key = previous_time = None
    fps = 0.
    tracker = Tracker()
    rows = []
    processed = False
    try:
        while True:
            loop_start = time.monotonic()
            choice = cv2.getTrackbarPos('Color 0 red 1 yellow 2 blue 3 green', controls)
            if choice < 0:
                break
            color = list(DEFAULT)[choice]
            if choice != selected:
                selected = choice
                for label, value in zip(labels, limits[color]):
                    cv2.setTrackbarPos(label, controls, value)
            current = [cv2.getTrackbarPos(label, controls) for label in labels]
            changed = current != limits[color]
            limits[color] = current
            fresh = False
            if args.mailbox:
                try:
                    stat = args.mailbox.stat()
                    key = stat.st_ino, stat.st_mtime_ns, stat.st_ctime_ns
                    if key != last_key:
                        if args.mailbox.suffix == '.jpgbox':
                            from jpeg_transport import receive
                            frame, _ = receive(args.mailbox)
                        else:
                            rgb, _ = mailbox.receive(args.mailbox)
                            frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                        last_key = key
                        fresh = True
                except OSError:
                    pass
            item = next(files, None)
            if item is not None:
                from jpeg_transport import receive
                frame, _ = receive(item)
                fresh = True
            if video is not None:
                fresh, incoming = video.read()
                if fresh:
                    frame = incoming
            now = time.monotonic()
            if fresh and previous_time is not None:
                rate = 1/max(now-previous_time, 1e-6)
                fps = rate if not fps else .9*fps + .1*rate
            if fresh:
                previous_time = now
            if frame is not None and (fresh or changed or not processed):
                height, width = frame.shape[:2]
                rows = tracker.update(detect(frame, limits, width*height*args.min_area_fraction), now, frame.shape)
                processed = True
            if frame is not None:
                cv2.imshow(raw, frame)
                cv2.imshow(window, render(frame, rows, fps if previous_time and now-previous_time < 1 else 0))
            wait = max(1, round(1000/(video.get(cv2.CAP_PROP_FPS) or 30))) if video and fresh else 5
            if item is not None:
                wait = max(1, 50-round(1000*(time.monotonic()-loop_start)))
            key = cv2.waitKey(wait) & 255
            if key in (27, ord('q')):
                break
            if key == ord('s'):
                temporary = args.config.with_suffix('.tmp')
                temporary.write_text(json.dumps(limits, indent=2)+'\n')
                temporary.replace(args.config)
                print(f'Saved {args.config}', flush=True)
    finally:
        if video is not None:
            video.release()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
