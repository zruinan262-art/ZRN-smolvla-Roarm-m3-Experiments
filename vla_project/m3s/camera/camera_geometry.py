"""CAM-001 像素空间及已验证内参的加载入口。"""
from pathlib import Path

import cv2
import numpy as np
import yaml

from calibration import camera_info, load_calibration

SIZE = (1280, 720)
MODES = ('raw', 'pinhole', 'fisheye')
VERSION = 'CAM-001.7/capture.zwJXwC'
CALIBRATIONS = (Path('/mnt/f/VLA_Resources/Camera/CAM-001/Calibration') /
                VERSION / 'results')


class CameraGeometry:
    def __init__(self, calibration_dir=CALIBRATIONS, *, resolution=SIZE, evidence="USER_CALIBRATION"):
        self.resolution = tuple(resolution)
        self.version = VERSION if Path(calibration_dir).resolve() == CALIBRATIONS.resolve() else str(Path(calibration_dir).resolve())
        self.models = {}
        self.errors = {}
        self.maps = {}
        for mode, expected in (('pinhole', 'plumb_bob'), ('fisheye', 'equidistant')):
            try:
                cal = load_calibration(Path(calibration_dir)/f'{mode}.yaml', resolution=self.resolution)
                if cal.model != expected or cal.evidence != evidence:
                    raise ValueError('unexpected model or calibration provenance')
                rectified_k = np.asarray(camera_info(cal)['p']).reshape(3, 4)[:, :3]
                self.models[mode] = cal, rectified_k
            except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as error:
                self.errors[mode] = str(error)

    def image(self, raw, mode):
        if mode == 'raw':
            return raw
        cal, k = self.models[mode]
        if raw.shape[:2] != (cal.height, cal.width):
            raise ValueError('image resolution does not match calibration')
        if mode not in self.maps:
            prepare = (cv2.fisheye.initUndistortRectifyMap if mode == 'fisheye'
                       else cv2.initUndistortRectifyMap)
            self.maps[mode] = prepare(cal.k, cal.d, cal.r, k, self.resolution, cv2.CV_16SC2)
        return cv2.remap(raw, *self.maps[mode], interpolation=cv2.INTER_LINEAR)

    def normalized(self, points, mode, lens):
        """将指定像素空间变换到原光学坐标系下的归一化相机射线。"""
        array = np.asarray(points, np.float64).reshape(-1, 1, 2)
        if mode == 'raw':
            cal, _ = self.models[lens]
            if lens == 'fisheye':
                rays = cv2.fisheye.undistortPoints(array, cal.k, cal.d).reshape(-1, 2)
            else:
                rays = cv2.undistortPointsIter(
                    array, cal.k, cal.d, None, None,
                    (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 200, 1e-12)).reshape(-1, 2)
            reconstructed = self.pixels(rays, 'raw', lens)
            residual = np.linalg.norm(reconstructed-array.reshape(-1, 2), axis=1)
            failed = np.flatnonzero(~np.isfinite(residual) | (residual > .01))
            if failed.size:
                raise ValueError(f'{lens} inverse projection unavailable at point indices {failed.tolist()}')
            return rays
        cal, k = self.models[mode]
        rays = np.column_stack((array.reshape(-1, 2), np.ones(len(array)))) @ np.linalg.inv(k).T @ cal.r
        return rays[:, :2] / rays[:, 2:]

    def pixels(self, normalized, mode, lens):
        rays = np.column_stack((normalized, np.ones(len(normalized))))
        if mode == 'raw':
            cal, _ = self.models[lens]
            project = cv2.fisheye.projectPoints if lens == 'fisheye' else cv2.projectPoints
            return project(rays.reshape(-1, 1, 3), np.zeros(3), np.zeros(3), cal.k, cal.d)[0].reshape(-1, 2)
        cal, k = self.models[mode]
        homogeneous = rays @ cal.r.T @ k.T
        return homogeneous[:, :2] / homogeneous[:, 2:]

    def convert(self, points, source, destination):
        """原图与校正图之间转换；同空间返回原坐标，不再次去畸变。"""
        if source not in MODES or destination not in MODES:
            raise ValueError('unknown pixel space')
        points = np.asarray(points, np.float64)
        if points.shape[-1:] != (2,) or not np.isfinite(points).all():
            raise ValueError('expected finite XY coordinates')
        if source == destination or points.size == 0:
            return points.copy()
        # 跨模型时以原始传感器像素为公共空间，分别使用两套独立拟合。
        if source != 'raw' and destination != 'raw':
            return self.convert(self.convert(points, source, 'raw'), 'raw', destination)
        lens = destination if source == 'raw' else source
        converted = self.pixels(self.normalized(points, source, lens), destination, lens)
        return converted.reshape(points.shape)

    def metadata(self, mode):
        return dict(image_processing_mode='raw', preview_processing_mode=mode,
                    calibration_resolution=list(self.resolution) if self.models else None,
                    calibration_version=self.version if self.models else None,
                    calibration_sha256={name: cal.sha256 for name, (cal, _) in self.models.items()})
