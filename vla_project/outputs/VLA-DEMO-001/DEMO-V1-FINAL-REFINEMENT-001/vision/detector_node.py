"""视觉节点仅订阅 Image 与 CameraInfo。失效心跳不会携带检测列表。"""
from collections import deque
import os
from pathlib import Path
import math
import time

from cv_bridge import CvBridge
import cv2
import numpy as np
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, CompressedImage, Image

from detect import detect
from image_evidence import Evidence
from image_transport import PngTransport
from roarm_vision_interfaces.msg import Detection, DetectionFrame
from wire import IMAGE_QOS, INFO, MAX_AGE, RAW, RESULT, ROOT, VIEWS, stamp_ns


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
        self.input_trace = None
        if os.getenv("ROARM_EXTENSION_TEST"):
            evidence = Path(os.environ["ROARM_UI_EVIDENCE"])
            self.input_trace = (evidence / "detector-inputs.tsv").open("w", buffering=1)
        self.create_subscription(CompressedImage, RAW+"/compressed", lambda msg: self.collect(0, msg), IMAGE_QOS)
        self.create_subscription(CameraInfo, INFO, lambda msg: self.collect(1, msg), 8)
        self.result = self.create_publisher(DetectionFrame, RESULT, 8)
        self.views = [self.create_publisher(Image, ROOT+"/"+name, IMAGE_QOS) for name in VIEWS]
        self.transport = PngTransport(self, ROOT+"/annotated")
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
        received_ns = self.get_clock().now().nanoseconds
        age = (received_ns-stamp)/1e9
        if self.input_trace:
            print(channel, stamp, received_ns, self.last_stamp, sep="\t", file=self.input_trace)
        if stamp <= self.last_stamp or not 0 <= age <= MAX_AGE:
            return
        queue = self.inputs[channel]
        queue[stamp] = msg
        while len(queue) > 8:
            del queue[min(queue)]
        if not all(stamp in pending for pending in self.inputs):
            return
        image, info = [pending.pop(stamp) for pending in self.inputs]
        key = bytes(image.data)
        # 无损 PNG 仅缩小传输体积。新帧仍单独校验时间戳和相机标定。
        if (image.header.frame_id != info.header.frame_id or not image.header.frame_id or
                image.format != "bgr8; png compressed bgr8" or
                not 1 <= info.width <= 4096 or not 1 <= info.height <= 4096 or
                key[:8] != b"\x89PNG\r\n\x1a\n" or key[12:16] != b"IHDR" or
                int.from_bytes(key[16:20], "big") != info.width or
                int.from_bytes(key[20:24], "big") != info.height or
                not all(map(math.isfinite, info.k)) or min(info.k[0], info.k[4]) <= 0):
            self.result.publish(DetectionFrame(header=image.header, frame_status="INVALID_IMAGE"))
            return
        begin = time.perf_counter()
        if key != self.pixel_key:
            try:
                pixels = cv2.imdecode(np.frombuffer(key, dtype=np.uint8), cv2.IMREAD_COLOR)
            except cv2.error:
                pixels = None
            if pixels is None or pixels.shape != (info.height, info.width, 3):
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
        if complete:
            self.transport.publish(image.header, views[-1])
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
