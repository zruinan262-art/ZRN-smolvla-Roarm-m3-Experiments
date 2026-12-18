"""联合专项离线验收。读取已归档数据，写入 F 盘独立目录。"""
import argparse
from itertools import islice
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

import cv2
import numpy as np

from extrinsics import BoardPose, detect_board, to_ros_message
from camera_geometry import CALIBRATIONS, CameraGeometry, MODES
from target import OBJECT

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'fast_track_003'))
import dashboard
from capture_store import CAM, ROOT, integrity
from jpeg_transport import decode_jpeg, read_packet


def geometry_checks(camera, frame):
    points = np.array([[150., 110.], [1170, 610], [640, 360], [190, 600], [1100, 80]])
    results = {}
    for mode in MODES:
        image = camera.image(frame, mode)
        assert image.shape == frame.shape
        if mode == 'raw':
            assert image is frame
            continue
        assert not np.array_equal(image, frame)
        corrected = camera.convert(points, 'raw', mode)
        assert np.array_equal(camera.convert(corrected, mode, mode), corrected)
        recovered = camera.convert(corrected, mode, 'raw')
        error = np.max(np.linalg.norm(recovered-points, axis=1))
        assert error < .01
        results[mode] = float(error)
    for source, dest in [('pinhole', 'fisheye'), ('fisheye', 'pinhole')]:
        original = camera.convert(points, 'raw', source)
        converted = camera.convert(original, source, dest)
        assert np.max(abs(converted-camera.convert(points, 'raw', dest))) < .01
    try:
        camera.convert([[10, 10]], 'raw', 'pinhole')
    except ValueError as error:
        assert 'inverse projection unavailable' in str(error)
    else:
        raise AssertionError('pinhole corner must reject unreliable inverse')
    corner = [[10., 10.]]
    restored = camera.convert(camera.convert(corner, 'raw', 'fisheye'), 'fisheye', 'raw')
    np.testing.assert_allclose(restored, corner, atol=.01)
    results['pinhole_corner_guard'] = 'raw (10,10) explicitly rejected'
    return results


def pose_checks(camera, report_dir):
    expected_rotation = cv2.Rodrigues(np.array([.18, -.28, .06]))[0]
    expected_shift = np.array([-.06, -.04, .55])
    check = np.array([[.03, .045], [.13, .025], [.055, .081], [.14, .08]])
    world = np.column_stack((check, np.zeros(len(check))))
    fit_mask = np.indices((6, 9)).sum(axis=0).ravel() % 2 == 0
    results = {}
    for lens in ('pinhole', 'fisheye'):
        def synthesize(xyz):
            local = xyz @ expected_rotation.T + expected_shift
            return camera.pixels(local[:, :2]/local[:, 2:], 'raw', lens)

        points = synthesize(OBJECT)
        pose = BoardPose(camera, lens, points, OBJECT[:, :2])
        np.testing.assert_allclose(pose.rotation, expected_rotation, atol=1e-7)
        np.testing.assert_allclose(pose.translation, expected_shift, atol=1e-7)
        np.testing.assert_allclose(pose.camera_to_board(pose.board_to_camera(world)), world, atol=1e-12)
        errors = pose.validate(synthesize(world), check)
        for space in MODES:
            projected = pose.board_to_pixel(world, space)
            np.testing.assert_allclose(projected, camera.convert(synthesize(world), 'raw', space), atol=.001)
            assert max(m['max_mm'] for m in pose.validate(projected, check, space).values()) < .001
        assert max(m['max_mm'] for m in errors.values()) < .001
        tf = pose.tf()
        assert tf['child_frame_id'] == 'cam_001_checkerboard_frame'
        (report_dir/f'{lens}-synthetic-tf.json').write_text(json.dumps(tf, indent=2))
        try:
            from builtin_interfaces.msg import Time
        except ImportError:
            ros_message = 'ROS2 Python messages unavailable'
        else:
            message = to_ros_message(tf, Time(sec=1))
            assert message.header.stamp.sec == 1 and message.child_frame_id == tf['child_frame_id']
            np.testing.assert_allclose(message.transform.translation.z, expected_shift[2])
            ros_message = 'TransformStamped verified'
        real = cv2.imread(str(CALIBRATIONS.parent/'validation/012.png'))
        points = detect_board(real)
        pose = BoardPose(camera, lens, points[fit_mask], OBJECT[fit_mask, :2])
        results[lens] = dict(synthetic_independent=errors, ros_message=ros_message,
                             real_same_image_holdout=pose.validate(points[~fit_mask], OBJECT[~fit_mask, :2]))
    return results


def run_dashboard(source_args, output, next_key):
    # 用真实 JPEG 执行正常界面循环，仅以脚本替代 HighGUI 按键和显示。
    trackbars = {}
    with (patch.object(sys, 'argv', ['dashboard.py', *source_args, '--output-root', str(output)]),
          patch.object(cv2, 'namedWindow'), patch.object(cv2, 'resizeWindow'),
          patch.object(cv2, 'setMouseCallback'),
          patch.object(cv2, 'imshow'), patch.object(cv2, 'destroyAllWindows'),
          patch.object(cv2, 'createTrackbar', side_effect=lambda k, w, i, *_: trackbars.update({k: i})),
          patch.object(cv2, 'getTrackbarPos', side_effect=lambda k, _: trackbars[k]),
          patch.object(cv2, 'waitKey', side_effect=next_key)):
        dashboard.main()


def verify_bundles(folder, purpose, modes, packets):
    [capture] = folder.glob(f'{purpose}.*')
    check = integrity(capture)
    assert check['valid'] and check['committed'] == len(modes)
    bundles = sorted(capture.glob('[0-9]*'))
    for bundle, mode, packet in zip(bundles, modes, packets, strict=True):
        meta = json.loads((bundle/'metadata.json').read_text())
        assert meta['preview_processing_mode'] == mode
        assert meta['image_processing_mode'] == 'raw'
        assert meta['calibration_resolution'] == [1280, 720]
        assert meta['calibration_version'] and len(meta['calibration_sha256']) == 2
        assert (bundle/'frame.jpg').read_bytes() == read_packet(packet)[0]
    return check


def dashboard_checks(packet_dir, report_dir):
    frames = list(islice(sorted(packet_dir.glob('*.jpgbox')), 7))
    if len(frames) != 7:
        raise ValueError('seven archived packets required')
    keys = iter(map(ord, 'p1p3pq'))
    run_dashboard(['--frames', str(packet_dir)], report_dir, lambda _: next(keys))
    photos = verify_bundles(report_dir, 'photo', ('pinhole', 'raw', 'fisheye'), frames[:6:2])

    mailbox = report_dir/'replay-mailbox.jpgbox'
    shutil.copyfile(frames[0], mailbox)
    commands = iter(zip('r3rrrq', frames[1:], strict=True))

    def publish_next(_):
        command, packet = next(commands)
        next_packet = mailbox.with_suffix('.tmp')
        shutil.copyfile(packet, next_packet)
        next_packet.replace(mailbox)
        return ord(command)

    run_dashboard(['--mailbox', str(mailbox)], report_dir, publish_next)
    # 两次启停后的两个会话各自连续，模式切换从下一帧起生效。
    records = sorted(report_dir.glob('record.*'), key=lambda path: path.stat().st_mtime_ns)
    by_start = {json.loads((path/'000001/metadata.json').read_text())['frame']['sequence']: path
                for path in records}
    assert len(by_start) == 2
    checks = []
    for indices, modes in [([0, 1, 2], ['pinhole', 'pinhole', 'fisheye']),
                           ([3, 4], ['fisheye', 'fisheye'])]:
        start = read_packet(frames[indices[0]])[1]['sequence']
        path = by_start[start]
        check = integrity(path)
        assert check['valid'] and check['committed'] == len(indices)
        for index, mode, bundle in zip(indices, modes, sorted(path.glob('[0-9]*')), strict=True):
            meta = json.loads((bundle/'metadata.json').read_text())
            assert meta['preview_processing_mode'] == mode and meta['image_processing_mode'] == 'raw'
            assert (bundle/'frame.jpg').read_bytes() == read_packet(frames[index])[0]
        checks.append(check)
    return dict(photos=photos, recording_sessions=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    cv2.setNumThreads(2)
    packet_dir = ROOT/'mjpg.Qyqpxv'
    jpeg, _ = read_packet(packet_dir/'000001.jpgbox')
    camera = CameraGeometry()
    assert set(camera.models) == {'pinhole', 'fisheye'}
    # 通过缺失目录验证原始模式依然可用。
    missing = CameraGeometry(CALIBRATIONS/'nonexistent')
    assert len(missing.errors) == 2 and not missing.models
    folder = Path(tempfile.mkdtemp(prefix='intrinsics-integration.', dir=ROOT))
    output = CAM/'Calibration/CAM-001.8'
    output.mkdir(exist_ok=True)
    pose_dir = Path(tempfile.mkdtemp(prefix='offline.', dir=output))
    print(f'{folder}\n{pose_dir}', flush=True)
    report = dict(pixel_roundtrip_max_px=geometry_checks(camera, decode_jpeg(jpeg)),
                  dashboard=dashboard_checks(packet_dir, folder))
    poses = pose_checks(camera, pose_dir)
    subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('extrinsics.py')),
                    str(CALIBRATIONS.parent/'validation/012.png'),
                    str(pose_dir/'board-image-pose.json')], check=True)
    cli = json.loads((pose_dir/'board-image-pose.json').read_text())
    assert cli['scope'] == 'CHECKERBOARD_RELATIVE_ONLY' and cli['validation_count'] == 27
    (pose_dir/'verification.json').write_text(json.dumps(poses, indent=2))
    report['extrinsic_report'] = str(pose_dir/'verification.json')
    (folder/'verification.json').write_text(json.dumps(report, indent=2))
    print('OFFLINE_VERIFIED')


if __name__ == '__main__':
    main()
