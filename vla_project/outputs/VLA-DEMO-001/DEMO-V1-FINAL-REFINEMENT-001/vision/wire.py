"""公共消息路径和时间戳工具，不含场景配置。"""
from rclpy.qos import QoSProfile, ReliabilityPolicy

# 预览大图采用短队列，避免积压旧图。CameraInfo 与 TF 仍按源时间戳配对。
IMAGE_QOS = QoSProfile(depth=2, reliability=ReliabilityPolicy.BEST_EFFORT)
ROOT = "/roarm_vision"
RAW = ROOT + "/camera/image_raw"
INFO = ROOT + "/camera/camera_info"
CAMERA_TRANSFORM = ROOT + "/camera/transform"
RESULT = ROOT + "/detections"
VIEWS = ("red_mask", "blue_mask", "combined_mask", "annotated")
MAX_AGE = .45


def stamp_ns(header):
    return header.stamp.sec * 10**9 + header.stamp.nanosec

LOCALIZATION = ROOT + "/localizations"
MARKERS = ROOT + "/localization_markers"
WORLD = "world"
OPTICAL = "roarm_vision/camera/optical_frame"
