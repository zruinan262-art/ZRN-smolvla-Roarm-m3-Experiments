"""使用归档 CAM-001 帧验收 ROI 功能，证据写入 F 盘。"""
import argparse
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import cv2
import numpy as np

import dashboard
from capture_store import Capture, ROOT, integrity
from dashboard import decode_jpeg, read_packet
from roi import RawROI, load_roi, save_roi


def geometry_checks(roi, frame):
    x, y, w, h = roi.xywh
    crop = roi.apply(frame)
    assert np.array_equal(crop, frame[y:y+h, x:x+w])
    sample = np.array([[x, y], [x+w-1, y+h-1], [x+.33*w, y+.42*h]])
    output_size = (360, 192)
    processed = roi.apply(frame, output_size)
    assert processed.shape[:2] == output_size[::-1]
    points = roi.convert_points(sample, output_size)
    restored = roi.convert_points(points, output_size, to_source=True)
    np.testing.assert_allclose(restored, sample, atol=1e-10)
    k = np.array([[800., 0, 900.], [0., 900., 540.], [0, 0, 1.]])
    rays = np.array([[.1, .2, 1.], [.3, -.2, 1.]])
    np.testing.assert_allclose((rays @ roi.intrinsics(k, roi.source_size, output_size).T)[:, :2],
                               roi.convert_points((rays @ k.T)[:, :2], output_size))
    try:
        roi.intrinsics(k, (1280, 720))
    except ValueError:
        pass
    else:
        raise AssertionError('different-resolution calibration accepted')
    return float(np.max(abs(restored-sample)))


def dashboard_checks(packet, folder, roi):
    replay = folder/'replay'
    replay.mkdir()
    shutil.copyfile(packet, replay/'000001.jpgbox')
    controls, callbacks, views, detections = {}, {}, [], []
    detector = dashboard.detect
    keys = iter(map(ord, 'wcp xlcq'.replace(' ', '')))
    events = iter(range(7))

    def press(_):
        if next(events) == 0:
            mouse = callbacks['CAM-001 Original']
            x, y, w, h = roi.xywh
            mouse(cv2.EVENT_LBUTTONDOWN, x+w-1, y+h-1, 0, None)
            mouse(cv2.EVENT_MOUSEMOVE, x, y, 0, None)
            mouse(cv2.EVENT_LBUTTONUP, x, y, 0, None)
        return next(keys)

    def detect(frame, limits, min_area):
        detections.append(frame.shape[1::-1])
        return detector(frame, limits, min_area)

    def display(name, frame):
        if name == 'CAM-001 Vision':
            views.append(frame.shape[1::-1])

    with (patch.object(sys, 'argv', ['dashboard.py', '--frames', str(replay),
                                    '--output-root', str(folder), '--mode', 'raw']),
          patch.object(cv2, 'namedWindow'), patch.object(cv2, 'resizeWindow'),
          patch.object(cv2, 'setMouseCallback', side_effect=lambda name, callback: callbacks.update({name: callback})),
          patch.object(cv2, 'imshow', side_effect=display), patch.object(cv2, 'destroyAllWindows'),
          patch.object(cv2, 'createTrackbar', side_effect=lambda k, w, i, *_: controls.update({k: i})),
          patch.object(cv2, 'getTrackbarPos', side_effect=lambda k, _: controls[k]),
          patch.object(cv2, 'waitKey', side_effect=press), patch.object(dashboard, 'detect', side_effect=detect)):
        dashboard.main()
    assert load_roi(folder/'roi.json') == roi
    assert roi.size in views and roi.source_size in views
    assert detections == [roi.source_size, roi.size, roi.source_size, roi.size]
    [photo] = folder.glob('photo.*')
    assert integrity(photo)['valid']
    original, meta = read_packet(packet)
    assert (photo/'000001/frame.jpg').read_bytes() == original
    record = json.loads((photo/'000001/metadata.json').read_text())
    assert record['preview_roi'] == roi.descriptor()
    capture = Capture(folder, 'record-test')
    capture.save(original, meta, (*roi.source_size[::-1], 3), {
        'image_processing_mode': 'raw', 'preview_processing_mode': 'raw',
        'calibration_sha256': {}, 'calibration_version': None, 'calibration_resolution': None,
        'preview_roi': roi.descriptor()})
    assert integrity(capture.path)['valid']
    return dict(detection_input_sizes=detections, preview_sizes=views,
                photo_jpeg_matches_source=True, record_jpeg_matches_source=(
                    (capture.path/'000001/frame.jpg').read_bytes() == original))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    folder = args.output.resolve()
    if not folder.is_relative_to(ROOT) or not args.packet.resolve().is_relative_to(ROOT):
        parser.error('use an archived packet and a new output directory on F:')
    folder.mkdir(parents=True)
    jpeg, _ = read_packet(args.packet)
    frame = decode_jpeg(jpeg)
    assert frame.shape[:2] == (1080, 1920)
    # 对比区仅作验收样例，不作为实际操作范围。
    roi = RawROI((1920, 1080), (175, 270, 1550, 810))
    report = dict(roundtrip_max_px=geometry_checks(roi, frame), **dashboard_checks(args.packet, folder, roi))
    marked = frame.copy()
    x, y, w, h = roi.xywh
    cv2.rectangle(marked, (x, y), (x+w-1, y+h-1), (0,255,255), 4)
    assert cv2.imwrite(str(folder/'full-with-roi.png'), marked)
    assert cv2.imwrite(str(folder/'cropped.png'), roi.apply(frame))
    save_roi(folder/'reset-profile.json', None)
    assert load_roi(folder/'reset-profile.json') is None
    report.update(roi=roi.descriptor(), profile_status='TEST_EXAMPLE_ONLY', reset_profile_verified=True)
    (folder/'verification.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    main()
