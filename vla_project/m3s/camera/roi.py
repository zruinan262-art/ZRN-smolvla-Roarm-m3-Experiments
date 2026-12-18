"""固定 ROI 几何。边界以原帧像素表示，右边和下边为开区间。"""
from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import cv2
import numpy as np


@dataclass(frozen=True)
class RawROI:
    source_size: tuple[int, int]
    xywh: tuple[int, int, int, int]

    def __post_init__(self):
        if (len(self.source_size) != 2 or len(self.xywh) != 4 or
                any(type(v) is not int for v in (*self.source_size, *self.xywh))):
            raise ValueError('ROI requires integer source size and XYWH')
        width, height = self.source_size
        x, y, w, h = self.xywh
        if min(x, y) < 0 or min(w, h) < 1 or x+w > width or y+h > height:
            raise ValueError('ROI is outside the source frame')

    @property
    def size(self):
        return self.xywh[2:]

    def apply(self, frame, output_size=None):
        """共享训练／推理入口。仅按显式请求缩放，输入原帧保持完整。"""
        if frame.shape[1::-1] != self.source_size:
            raise ValueError('ROI resolution does not match source frame')
        x, y, w, h = self.xywh
        cropped = frame[y:y+h, x:x+w]
        if output_size is None or tuple(output_size) == self.size:
            return cropped
        matrix = self.pixel_transform(output_size)
        interpolation = cv2.INTER_AREA if max(matrix[0, 0], matrix[1, 1]) <= 1 else cv2.INTER_LINEAR
        return cv2.resize(cropped, output_size, interpolation=interpolation)

    def pixel_transform(self, output_size=None):
        # OpenCV resize 使用像素中心映射。仅裁剪时只减去 ROI 左上角。
        x, y, w, h = self.xywh
        out_w, out_h = self.size if output_size is None else output_size
        if any(type(v) is not int or v < 1 for v in (out_w, out_h)):
            raise ValueError('output dimensions must be positive integers')
        sx, sy = out_w/w, out_h/h
        return np.array([[sx, 0., -sx*x+(sx-1)/2],
                         [0., sy, -sy*y+(sy-1)/2],
                         [0., 0., 1.]])

    def convert_points(self, points, output_size=None, *, to_source=False):
        matrix = self.pixel_transform(output_size)
        if to_source:
            matrix = np.linalg.inv(matrix)
        return np.asarray(points, np.float64) @ matrix[:2, :2].T + matrix[:2, 2]

    def intrinsics(self, matrix, calibration_size, output_size=None):
        """对同分辨率、同像素空间的 K 或 P 左乘坐标变换；畸变系数保持原值。"""
        matrix = np.asarray(matrix, np.float64)
        if tuple(calibration_size) != self.source_size or matrix.shape not in ((3, 3), (3, 4)):
            raise ValueError('ROI requires a same-resolution 3x3 K or 3x4 P')
        return self.pixel_transform(output_size) @ matrix

    def descriptor(self):
        return dict(pixel_space='raw', source_resolution=list(self.source_size),
                    xywh=list(self.xywh), cropped_resolution=list(self.size))

    @classmethod
    def from_descriptor(cls, value):
        if value['pixel_space'] != 'raw':
            raise ValueError('ROI must use raw pixels')
        roi = cls(tuple(value['source_resolution']), tuple(value['xywh']))
        if tuple(value['cropped_resolution']) != roi.size:
            raise ValueError('ROI crop size does not match XYWH')
        return roi


def load_roi(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if data['schema_version'] != 1 or data['camera'] != 'CAM-001':
        raise ValueError('unsupported ROI profile')
    return None if data['roi'] is None else RawROI.from_descriptor(data['roi'])


def save_roi(path, roi):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(schema_version=1, camera='CAM-001', roi=roi.descriptor() if roi else None)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        json.dump(data, stream, indent=2)
        temporary = Path(stream.name)
    temporary.replace(path)
