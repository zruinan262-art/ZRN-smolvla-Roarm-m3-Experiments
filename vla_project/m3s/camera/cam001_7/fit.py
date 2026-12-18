"""Fit pinhole and fisheye models with untouched validation photographs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2
import numpy as np
import yaml

from target import (MIN_SHARPNESS, MIN_TRAIN, MIN_VALIDATION, OBJECT, PATTERN,
                    SIZE, SQUARE_M, corners, quality, repeated_pose)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from calibration import load_calibration, rectify

ROOT = Path('/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7')


def scan(folder, hashes, poses, synthetic, size=SIZE):
    accepted, rejected = [], []
    paths = sorted(folder.iterdir()) if folder.is_dir() else []
    for path in paths:
        if path.suffix.lower() not in ('.png', '.jpeg', '.jpg'):
            continue
        frame = cv2.imread(str(path))
        if frame is None or frame.shape[:2] != size[::-1]:
            rejected.append(dict(file=path.name, reason='Unreadable or wrong resolution'))
            continue
        digest = hashlib.sha256(frame.tobytes()).hexdigest()
        if digest in hashes:
            rejected.append(dict(file=path.name, reason='Duplicate image pixels'))
            continue
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        points = corners(gray)
        if points is None and not synthetic:
            points = corners(gray, live=True)
        if points is None:
            rejected.append(dict(file=path.name, reason='Full board not detected'))
            continue
        metrics = quality(gray, points)
        if not synthetic and (metrics['sharpness'] < MIN_SHARPNESS or
                              metrics['area'] < .035 or metrics['margin'] < 8 or
                              repeated_pose(points, poses)):
            rejected.append(dict(file=path.name, reason='Blur, framing, or duplicate pose',
                                 quality=metrics))
            continue
        hashes.add(digest)
        poses.append(points)
        accepted.append((path, points, metrics))
    return accepted, rejected


def train(samples, fisheye, size=SIZE):
    images = [sample[1].reshape(-1, 1, 2) for sample in samples]
    if fisheye:
        objects = [OBJECT.reshape(1, -1, 3)]*len(images)
        flags = cv2.fisheye.CALIB_RECOMPUTE_EXTRINSIC | cv2.fisheye.CALIB_FIX_SKEW | cv2.fisheye.CALIB_CHECK_COND
        criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-8)
        return cv2.fisheye.calibrate(objects, images, size, None, None, flags=flags, criteria=criteria)
    return cv2.calibrateCamera([OBJECT.astype(np.float32)]*len(images), images, size, None, None)


def project(fisheye, k, d, r, t):
    if fisheye:
        return cv2.fisheye.projectPoints(OBJECT.reshape(1, -1, 3), r, t, k, d)[0].reshape(-1, 2)
    return cv2.projectPoints(OBJECT, r, t, k, d)[0].reshape(-1, 2)


def summarize(errors):
    return dict(rms=float(np.sqrt(np.mean(errors**2))), median=float(np.median(errors)),
                p95=float(np.percentile(errors, 95)), maximum=float(np.max(errors)))


def validate_view(points, fisheye, k, d):
    # 行列交错划分，保持用于求姿态的角点覆盖整张板；另一半只用于计分。
    pose = np.indices((PATTERN[1], PATTERN[0])).sum(axis=0).ravel() % 2 == 0
    measured = points[pose].reshape(-1, 1, 2)
    if fisheye:
        measured = cv2.fisheye.undistortPoints(measured, k, d, P=k)
    ok, r, t = cv2.solvePnP(OBJECT[pose], measured, k, None if fisheye else d)
    if not ok:
        raise ValueError('validation pose estimation failed')
    predicted = project(fisheye, k, d, r, t)
    return np.linalg.norm(predicted[~pose]-points[~pose], axis=1)


def straightness(points):
    # 用每行、每列的最佳拟合直线衡量角点弯曲程度，单位为像素。
    grid = points.reshape(PATTERN[1], PATTERN[0], 2)
    residuals = []
    for lines in (grid, grid.transpose(1, 0, 2)):
        for line in lines:
            centered = line - line.mean(axis=0)
            _, _, axes = np.linalg.svd(centered, full_matrices=False)
            residuals.extend(centered @ axes[-1])
    return np.asarray(residuals)



def export(output, training, validation, fisheye, source, evidence, size=SIZE):
    name = 'fisheye' if fisheye else 'pinhole'
    rms, k, d, rotations, shifts = train(training, fisheye, size)
    if not np.isfinite(rms) or not all(np.isfinite(a).all() for a in (k, d)):
        raise ValueError('nonfinite calibration results')
    rotation = np.eye(3)
    if fisheye:
        new_k = cv2.fisheye.estimateNewCameraMatrixForUndistortRectify(k, d, size, rotation, balance=0.)
    else:
        new_k = cv2.getOptimalNewCameraMatrix(k, d, size, 0., size)[0]
    model = dict(image_width=size[0], image_height=size[1],
                 distortion_model='equidistant' if fisheye else 'plumb_bob', camera_matrix=k.tolist(),
                 distortion_coefficients=d.ravel().tolist(), rectification_matrix=rotation.tolist(),
                 projection_matrix=np.column_stack((new_k, np.zeros(3))).tolist(),
                 provenance=dict(source=source, evidence=evidence, status='CANDIDATE', square_size_m=SQUARE_M))
    train_errors = [(path.name, np.linalg.norm(project(fisheye, k, d, r, t)-points, axis=1))
                    for (path, points, _), r, t in zip(training, rotations, shifts)]
    validation_errors = [(path.name, validate_view(points, fisheye, k, d))
                         for path, points, _ in validation]
    model['metrics'] = dict(opencv_training_rms_px=float(rms),
                            validation_protocol='Separate photographs; pose from 27 points, score other 27')
    for phase, errors in [('training', train_errors), ('validation', validation_errors)]:
        model['metrics'][phase] = dict(aggregate_px=summarize(np.concatenate([e for _, e in errors])),
                                       images=[dict(file=p, **summarize(e)) for p, e in errors])
    restore = cv2.fisheye.undistortPoints if fisheye else cv2.undistortPoints
    line_errors = []
    for image, points, _ in validation:
        corrected = restore(points.reshape(-1, 1, 2), k, d, P=new_k)
        raw_error, corrected_error = straightness(points), straightness(corrected)
        if not np.isfinite(corrected_error).all():
            raise ValueError('nonfinite undistorted validation points')
        line_errors.append(dict(file=image.name, raw_px=summarize(abs(raw_error)),
                                corrected_px=summarize(abs(corrected_error))))
    model['metrics']['validation_grid_straightness'] = line_errors
    path = output/f'{name}.yaml'
    path.write_text(yaml.safe_dump(model, sort_keys=False), encoding='utf-8')
    (output/f'{name}.json').write_text(json.dumps(model, indent=2), encoding='utf-8')
    calibration = load_calibration(path, resolution=size)
    for image, _, _ in validation:
        raw = cv2.imread(str(image))
        comparison = np.hstack([raw, rectify(raw, calibration)])
        for x, label in ((16, 'Original'), (size[0]+16, name)):
            cv2.putText(comparison, label, (x, 34), cv2.FONT_HERSHEY_SIMPLEX, 1., (0, 0, 255), 2)
        if not cv2.imwrite(str(output/f'{name}-{image.stem}-comparison.png'), comparison):
            raise OSError('could not write comparison')
    return model['metrics']


def write_summary(output, report):
    lines = [
        '# CAM-001.7 内参标定',
        '',
        f"状态为 `{report['status']}`。单格 {SQUARE_M:g} m，9 × 6 内部角点。",
        f"有效训练图 {report['train_used']} 张，独立验证图 {report['validation_used']} 张，"
        f"训练角点覆盖 {len(report['coverage_cells'])}/9 格。",
        '',
        '| 模型 | 验证重投影 RMS (px) | P95 (px) | 校正前／后平均逐图直线 RMS (px) |',
        '|---|---:|---:|---:|',
    ]
    for name, metrics in report['models'].items():
        if 'error' in metrics:
            lines.append(f'| {name} | 拟合失败 | | |')
            continue
        error = metrics['validation']['aggregate_px']
        grid = metrics['validation_grid_straightness']
        raw = np.mean([view['raw_px']['rms'] for view in grid])
        corrected = np.mean([view['corrected_px']['rms'] for view in grid])
        lines.append(f"| {name} | {error['rms']:.4f} | {error['p95']:.4f} | "
                     f"{raw:.4f} / {corrected:.4f} |")
    lines.extend(['', '通过对应模型的 comparison PNG 检查边缘弯曲、裁切和拉伸。'
                  '逐图误差、拒收原因和失败详情见 report.json。'])
    (output/'REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')



def main():
    cv2.setNumThreads(2)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('session', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--synthetic', action='store_true', help='Label offline fixtures as synthetic')
    parser.add_argument('--size', choices=('1280x720', '1920x1080'), default='1280x720')
    args = parser.parse_args()
    size = tuple(map(int, args.size.split('x')))
    output = args.output.resolve()
    output_root = ROOT if size == SIZE else ROOT/'1080p'
    if not output.is_relative_to(output_root):
        parser.error('output must be inside CAM-001.7 calibration directory')
    training_dir, validation_dir = (args.session/'train').resolve(), (args.session/'validation').resolve()
    captured = (args.session/'capture-summary.json').is_file()
    if training_dir == validation_dir or (not captured and
                                           not all(p.is_dir() for p in (training_dir, validation_dir))):
        parser.error('separate train/ and validation/ directories or a completed capture are required')
    hashes, poses = set(), []
    training, rejected_train = scan(training_dir, hashes, poses, args.synthetic, size)
    validation, rejected_validation = scan(validation_dir, hashes, poses, args.synthetic, size)
    coverage = set().union(*(set(metrics['bins']) for _, _, metrics in training))
    output.mkdir()
    report = dict(resolution=list(size), square_size_m=SQUARE_M, train_used=len(training), validation_used=len(validation), coverage_cells=sorted(coverage),
                  rejected_train=rejected_train, rejected_validation=rejected_validation,
                  samples={phase: [{**metrics, 'file': path.name} for path, _, metrics in entries]
                           for phase, entries in [('train', training), ('validation', validation)]},
                  models={})
    minimum_train, minimum_validation = (12, 4) if args.synthetic else (MIN_TRAIN, MIN_VALIDATION)
    if len(training) < minimum_train or len(validation) < minimum_validation or len(coverage) < 7:
        report['status'] = 'NEED_MORE_DIVERSE_IMAGES'
    else:
        for fisheye in (False, True):
            name = 'fisheye' if fisheye else 'pinhole'
            try:
                report['models'][name] = export(
                    output, training, validation, fisheye, str(args.session.resolve()),
                    'SYNTHETIC_TEST' if args.synthetic else 'USER_CALIBRATION', size)
            except (ValueError, cv2.error) as error:
                report['models'][name] = dict(error=str(error))
        report['status'] = ('CANDIDATES_READY' if all('error' not in r for r in report['models'].values())
                            else 'MODEL_FIT_INCOMPLETE')
    (output/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    write_summary(output, report)
    print(f"{report['status']}: {output/'report.json'}")
    return 0 if report['status'] == 'CANDIDATES_READY' else 2


if __name__ == '__main__':
    raise SystemExit(main())
