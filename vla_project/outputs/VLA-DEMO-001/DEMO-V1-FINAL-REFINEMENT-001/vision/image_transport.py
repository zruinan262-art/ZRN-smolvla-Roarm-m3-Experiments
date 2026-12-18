"""Lossless image transport with the original capture header."""
import os
from pathlib import Path

import cv2
from sensor_msgs.msg import CompressedImage

from wire import IMAGE_QOS, stamp_ns


class PngTransport:
    def __init__(self, node, topic):
        self.clock = node.get_clock()
        self.trace = None
        if os.getenv("ROARM_EXTENSION_TEST"):
            evidence = Path(os.environ["ROARM_UI_EVIDENCE"])
            self.trace = (evidence / (topic.rsplit("/", 1)[-1] + "-png.tsv")).open("w", buffering=1)
        self.output = node.create_publisher(CompressedImage, topic + "/compressed", IMAGE_QOS)
        self.previous_pixels = None
        self.encoded = None

    def publish(self, header, bgr):
        pixels = bgr.tobytes()
        if pixels != self.previous_pixels:
            ok, png = cv2.imencode(".png", bgr, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            if not ok:
                raise RuntimeError("PNG image encoding failed")
            self.previous_pixels = pixels
            self.encoded = png.tobytes()
        frame = CompressedImage(header=header, format="bgr8; png compressed bgr8", data=self.encoded)
        self.output.publish(frame)
        if self.trace:
            print(stamp_ns(header), self.clock.now().nanoseconds, len(self.encoded),
                  header.frame_id, sep="\t", file=self.trace)
