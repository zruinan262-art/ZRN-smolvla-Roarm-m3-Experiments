"""CAM-001.8 棋盘格外参及平面定位工具。"""
import argparse
import csv
import json
from pathlib import Path
import re
import sys

import cv2
import numpy as np

camera_dir = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(camera_dir), str(camera_dir/'cam001_7')]
from camera_geometry import CameraGeometry, SIZE
from roi import load_roi
from target import OBJECT, SQUARE_M, corners


def quaternion(rotation):
    # 由 Rodrigues 旋转向量得到 ROS 所用的 xyzw 四元数。
    axis_angle = cv2.Rodrigues(rotation)[0].ravel()
    angle = np.linalg.norm(axis_angle)
    xyz = axis_angle * (0.5 * np.sinc(angle / (2 * np.pi)))
    return dict(zip(('x', 'y', 'z', 'w'), [*xyz.tolist(), float(np.cos(angle/2))]))


class BoardPose:
    def __init__(self, geometry, lens, image_points, board_points, space='raw'):
        self.geometry, self.lens = geometry, lens
        board = np.asarray(board_points, np.float64)
        if (board.ndim != 2 or board.shape[1] != 2 or len(board) < 4 or
                not np.isfinite(board).all() or np.linalg.matrix_rank(board-board.mean(axis=0)) < 2):
            raise ValueError('four or more finite noncollinear board points required')
        rays = self.camera_rays(image_points, space)
        if len(rays) != len(board) or not np.isfinite(rays).all():
            raise ValueError('finite matching image points required')
        xyz = np.column_stack((board, np.zeros(len(board))))
        # 只在归一化射线上求姿态，不把原畸变再传给 solvePnP。
        ok, rotation, translation = cv2.solvePnP(xyz, rays, np.eye(3), None)
        if not ok:
            raise ValueError('solvePnP failed')
        self.rotation = cv2.Rodrigues(rotation)[0]
        self.translation = translation.ravel()
        if np.any(self.board_to_camera(xyz)[:, 2] <= 0):
            raise ValueError('board must be in front of the camera')
        # Homography 的输入为无畸变归一化坐标，输出为板平面的米。
        self.homography = cv2.findHomography(rays, board, method=0)[0]
        if self.homography is None or not np.isfinite(self.homography).all():
            raise ValueError('homography fit failed')
        self.fit_points = board.copy()

    def camera_rays(self, image_points, space):
        if space not in ('raw', self.lens):
            image_points = self.geometry.convert(image_points, space, 'raw')
            space = 'raw'
        return self.geometry.normalized(image_points, space, self.lens)

    def board_to_camera(self, xyz):
        return np.asarray(xyz) @ self.rotation.T + self.translation

    def camera_to_board(self, xyz):
        return (np.asarray(xyz) - self.translation) @ self.rotation

    def board_to_pixel(self, xyz, space='raw'):
        camera = self.board_to_camera(xyz)
        if np.any(camera[:, 2] <= 0):
            raise ValueError('board point is outside the forward camera half-space')
        rays = camera[:, :2]/camera[:, 2:]
        if space in ('raw', self.lens):
            return self.geometry.pixels(rays, space, self.lens)
        return self.geometry.convert(self.geometry.pixels(rays, 'raw', self.lens), 'raw', space)

    def locate(self, image_points, space='raw'):
        rays = self.camera_rays(image_points, space)
        direction = np.column_stack((rays, np.ones(len(rays)))) @ self.rotation
        origin = self.camera_to_board(np.zeros(3))
        if np.any(abs(direction[:, 2]) < 1e-10):
            raise ValueError('viewing ray is parallel to the board plane')
        scale = -origin[2]/direction[:, 2]
        if np.any(scale <= 0):
            raise ValueError('board intersection is behind the camera')
        plane = origin + direction*scale[:, None]
        homogeneous = np.column_stack((rays, np.ones(len(rays)))) @ self.homography.T
        if np.any(abs(homogeneous[:, 2]) < 1e-10):
            raise ValueError('homography maps a sample to infinity')
        return plane[:, :2], homogeneous[:, :2]/homogeneous[:, 2:]

    def validate(self, image_points, known_xy, space='raw'):
        known = np.asarray(known_xy, np.float64)
        if (known.ndim != 2 or known.shape[1] != 2 or len(known) == 0 or
                not np.isfinite(known).all()):
            raise ValueError('independent finite reference XY required')
        if np.any(np.linalg.norm(known[:, None] - self.fit_points, axis=2) < 1e-8):
            raise ValueError('validation contains fitting points')
        estimates = self.locate(image_points, space)
        if len(estimates[0]) != len(known):
            raise ValueError('validation pixels and reference points differ in count')
        results = {}
        for name, estimated in zip(('solvepnp_ray_plane', 'homography'), estimates):
            errors = np.linalg.norm(estimated - known, axis=1)*1000
            results[name] = dict(rms_mm=float(np.sqrt(np.mean(errors**2))),
                                 median_mm=float(np.median(errors)), max_mm=float(np.max(errors)),
                                 samples_mm=errors.tolist())
        return results

    def tf(self, parent='cam_001_optical_frame', child='cam_001_checkerboard_frame'):
        if (not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*_optical_frame', parent) or
                not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*_checkerboard_frame', child)):
            raise ValueError('use explicit optical and checkerboard frame names')
        return dict(header=dict(frame_id=parent), child_frame_id=child,
                    transform=dict(translation=dict(zip(('x', 'y', 'z'), self.translation.tolist())),
                                   rotation=quaternion(self.rotation)))


def to_ros_message(transform, stamp):
    """在已有 ROS2 节点内构建 TransformStamped，由调用方提供时间戳。"""
    from geometry_msgs.msg import TransformStamped

    message = TransformStamped()
    message.header.frame_id = transform['header']['frame_id']
    message.header.stamp = stamp
    message.child_frame_id = transform['child_frame_id']
    for group, values in transform['transform'].items():
        for name, value in values.items():
            setattr(getattr(message.transform, group), name, value)
    return message


def detect_board(image, size=SIZE, roi=None):
    expected = roi.size if roi else size
    if image is None or image.shape[1::-1] != expected:
        raise ValueError(f'expected a raw {expected} CAM-001 image')
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    points = corners(gray)
    if points is None:
        points = corners(gray, live=True)
    if points is None:
        raise ValueError('all 54 checkerboard corners are required')
    return roi.convert_points(points, to_source=True) if roi else points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='raw board image or exact raw ROI crop')
    parser.add_argument('output', type=Path, help='new JSON report under F: Calibration')
    parser.add_argument('--lens', choices=('pinhole', 'fisheye'), default='pinhole')
    parser.add_argument('--validation-csv', type=Path,
                        help='independent u,v,x_m,y_m correspondences from the same fixed geometry')
    parser.add_argument('--reverse', action='store_true', help='reverse detector ordering to match a marked origin')
    parser.add_argument('--intrinsics-dir', type=Path, help='directory containing matching full-frame YAML')
    parser.add_argument('--size', choices=('1280x720', '1920x1080'), default='1280x720')
    parser.add_argument('--roi-profile', type=Path, help='profile for an already cropped raw input and CSV pixels')
    args = parser.parse_args()
    size = tuple(map(int, args.size.split('x')))
    if size != SIZE and args.intrinsics_dir is None:
        parser.error('1080p requires measured 1920x1080 intrinsics')
    geometry = (CameraGeometry(args.intrinsics_dir, resolution=size) if args.intrinsics_dir
                else CameraGeometry())
    if args.lens not in geometry.models:
        parser.error(f'matching intrinsics missing: {geometry.errors.get(args.lens)}')
    roi = load_roi(args.roi_profile) if args.roi_profile else None
    if args.roi_profile and (roi is None or roi.source_size != size):
        parser.error('ROI must match the selected full-frame resolution')
    root = Path('/mnt/f/VLA_Resources/Camera/CAM-001/Calibration')
    if not args.output.resolve().is_relative_to(root):
        parser.error('output must be in F: Calibration')
    cv2.setNumThreads(2)
    detected = detect_board(cv2.imread(str(args.image)), size, roi)
    if args.reverse:
        detected = detected[::-1]
    # 无额外参考时使用同一图片的交错留出角点，明确它只验证板内定位。
    fit_mask = np.ones(len(OBJECT), bool)
    validation = detected, OBJECT[:, :2]
    protocol = 'INDEPENDENT_REFERENCE_SAME_FIXED_GEOMETRY'
    if args.validation_csv:
        with args.validation_csv.open(newline='', encoding='utf-8-sig') as stream:
            values = np.array([[float(row[key]) for key in ('u', 'v', 'x_m', 'y_m')]
                               for row in csv.DictReader(stream)])
        if values.size == 0 or not np.isfinite(values).all():
            parser.error('validation CSV must include finite u,v,x_m,y_m rows')
        pixels = roi.convert_points(values[:, :2], to_source=True) if roi else values[:, :2]
        validation = pixels, values[:, 2:]
    else:
        fit_mask = np.indices((6, 9)).sum(axis=0).ravel() % 2 == 0
        validation = detected[~fit_mask], OBJECT[~fit_mask, :2]
        protocol = 'HELD_OUT_CORNERS_SAME_IMAGE'
    pose = BoardPose(geometry, args.lens, detected[fit_mask], OBJECT[fit_mask, :2])
    report = dict(scope='CHECKERBOARD_RELATIVE_ONLY', source=str(args.image.resolve()),
                  lens=args.lens, input_roi=roi.descriptor() if roi else None, calibration=geometry.metadata('raw'), square_size_m=SQUARE_M,
                  ordering='reversed' if args.reverse else 'detector',
                  protocol=protocol, fit_count=int(fit_mask.sum()), validation_count=len(validation[0]),
                  validation=pose.validate(*validation), tf=pose.tf(),
                  normalized_to_board_homography=pose.homography.tolist())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(args.output)


if __name__ == '__main__':
    main()
