"""视觉节点仅订阅 Image 与 CameraInfo。失效心跳不会携带检测列表。"""
from collections import deque
import math
import time

from cv_bridge import CvBridge, CvBridgeError
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image

from detect import detect
from image_evidence import Evidence
from roarm_vision_interfaces.msg import Detection, DetectionFrame
from wire import INFO, MAX_AGE, RAW, RESULT, ROOT, VIEWS, stamp_ns


class Detector(Node):
    def __init__(self):
        super().__init__("opencv_detector")
        self.bridge = CvBridge()
        self.inputs = ({}, {})
        self.last_header = None
        self.last_stamp = 0
        self.last_valid = None
        self.images = Evidence("detector")
        self.pixel_key = None
        self.cached_detection = None
        self.received = deque(maxlen=32)
        self.create_subscription(Image, RAW, lambda msg: self.collect(0, msg), 8)
        self.create_subscription(CameraInfo, INFO, lambda msg: self.collect(1, msg), 8)
        self.result = self.create_publisher(DetectionFrame, RESULT, 8)
        self.views = [self.create_publisher(Image, ROOT+"/"+name, 5) for name in VIEWS]
        self.create_timer(.10, self.heartbeat)

    def heartbeat(self):
        source_age = (self.get_clock().now().nanoseconds-self.last_stamp)/1e9
        if self.last_valid is None or source_age > MAX_AGE or time.monotonic()-self.last_valid > MAX_AGE:
            self.received.clear()
            msg = DetectionFrame(frame_status="NO_IMAGE" if self.last_header is None else "STALE_IMAGE")
            if self.last_header is not None:
                msg.header = self.last_header
            self.result.publish(msg)

    def collect(self, channel, msg):
        stamp = stamp_ns(msg.header)
        age = (self.get_clock().now().nanoseconds-stamp)/1e9
        if stamp <= self.last_stamp or not 0 <= age <= MAX_AGE:
            return
        queue = self.inputs[channel]
        queue[stamp] = msg
        while len(queue) > 8:
            del queue[min(queue)]
        if not all(stamp in pending for pending in self.inputs):
            return
        image, info = [pending.pop(stamp) for pending in self.inputs]
        if (image.header.frame_id != info.header.frame_id or not image.header.frame_id or
                (image.width, image.height) != (info.width, info.height) or
                not 1 <= image.width <= 4096 or not 1 <= image.height <= 4096 or
                image.encoding not in ("rgb8", "bgr8") or image.step < 3*image.width or
                len(image.data) != image.step*image.height or
                not all(map(math.isfinite, info.k)) or min(info.k[0], info.k[4]) <= 0):
            self.result.publish(DetectionFrame(header=image.header, frame_status="INVALID_IMAGE"))
            return
        begin = time.perf_counter()
        # 合成相机静止时新帧经常逐字节相同。缓存只复用像素运算，
        # 每一帧仍独立验证时间戳、CameraInfo，并由定位器查同帧 TF。
        key = (image.width, image.height, image.encoding, image.step, image.is_bigendian, bytes(image.data))
        if key != self.pixel_key:
            try:
                pixels = self.bridge.imgmsg_to_cv2(image, "bgr8")
            except (CvBridgeError, ValueError):
                self.result.publish(DetectionFrame(header=image.header, frame_status="INVALID_IMAGE"))
                return
            self.cached_detection = detect(pixels)
            self.pixel_key = key
        rows, views = self.cached_detection
        elapsed = (time.perf_counter()-begin)*1000
        now = time.monotonic()
        self.last_valid = now
        self.last_stamp = stamp
        self.last_header = image.header
        self.received.append(now)
        fps = ((len(self.received)-1)/(now-self.received[0])) if len(self.received) > 1 else 0.
        complete = len(rows) == 4 and {
            row["detection_id"] for row in rows if row["detection_status"] == "VALID"
        } == {1, 2, 3, 4}
        for out, view in zip(self.views, views):
            # 保留原始诊断消息。只有真实四类均有效时才提供可配对的展示层标注。
            if out.get_subscription_count() == 0 or (out is self.views[-1] and not complete):
                continue
            annotated = self.bridge.cv2_to_imgmsg(view, "mono8" if view.ndim == 2 else "bgr8")
            annotated.header = image.header
            out.publish(annotated)
        result = DetectionFrame(header=image.header, frame_status="VALID_FRAME", camera_info=info,
                                receive_fps=fps, processing_ms=elapsed,
                                detections=[Detection(**row) for row in rows])
        self.result.publish(result)
        self.images.record(result.header, views[-1], result)
