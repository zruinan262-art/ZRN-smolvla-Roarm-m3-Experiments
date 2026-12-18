"""矩阵证据旁路。按内容复用 PNG；源时间戳记录实际已发布的帧。"""
import hashlib
import json
import os
from pathlib import Path

import cv2
from rosidl_runtime_py.convert import message_to_ordereddict

from wire import stamp_ns


class Evidence:
    def __init__(self, channel):
        self.root = None
        self.channel = channel
        if os.getenv("ROARM_EXTENSION_TEST"):
            self.root = Path(os.environ["ROARM_UI_EVIDENCE"])/"vision-media"
            self.root.mkdir(exist_ok=True)

    def record(self, header, image, detections=None):
        if self.root is None:
            return
        key = hashlib.sha256(image.tobytes()).hexdigest()
        asset = self.root/(self.channel+"-"+key+".png")
        if not asset.is_file() and not cv2.imwrite(str(asset),image):
            raise RuntimeError("Cannot record emitted image")
        row = {"stamp_ns": stamp_ns(header), "png": asset.name}
        if detections is not None:
            row["detections"] = message_to_ordereddict(detections)
        with (self.root/(self.channel+".jsonl")).open("a") as stream:
            print(json.dumps(row),file=stream)
