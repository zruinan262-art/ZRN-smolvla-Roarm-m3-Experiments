"""合成相机发布端，向检测器发送的消息只有 RGB 和标定。"""
from dataclasses import dataclass
import math

import numpy as np
from cv_bridge import CvBridge
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image
from tf2_ros import TransformBroadcaster

from render import CX, CY, EYE, FOCAL, HEIGHT, LOOK, WIDTH, render, scene, unit
from image_transport import PngTransport
from wire import IMAGE_QOS, INFO, OPTICAL, RAW, WORLD


@dataclass
class Frame:
    pixels: np.ndarray
    eye: np.ndarray
    rotation: np.ndarray
    intrinsics: tuple
    objects: list


def make_frame(case="V01", xy=None, eye=EYE, look=LOOK, intrinsics=(FOCAL, FOCAL, CX, CY)):
    eye = np.asarray(eye, dtype=float)
    forward = unit(np.asarray(look)-eye)
    right = unit(np.cross(forward, [0., 0., 1.]))
    rotation = np.column_stack((right, np.cross(forward, right), forward))
    objects = scene(case)
    if xy is not None:
        for obj, position in zip(objects, xy):
            obj["center"][:2] = list(position)
    intrinsics = tuple(float(value) for value in intrinsics)
    return Frame(render(case, objects, eye, rotation, intrinsics), eye, rotation, intrinsics, objects)


class Camera(Node):
    def __init__(self, name="synthetic_rgb_camera"):
        super().__init__(name)
        self.bridge = CvBridge()
        self.raw = self.create_publisher(Image, RAW, IMAGE_QOS)
        self.transport = PngTransport(self, RAW)
        self.info = self.create_publisher(CameraInfo, INFO, 32)
        self.tf = TransformBroadcaster(self)

    def messages(self, frame, stamp):
        fx, fy, cx, cy = frame.intrinsics
        image = self.bridge.cv2_to_imgmsg(frame.pixels, "rgb8")
        image.header.frame_id = OPTICAL
        image.header.stamp = stamp
        info = CameraInfo(header=image.header, width=WIDTH, height=HEIGHT,
                          distortion_model="plumb_bob", d=[0.]*5,
                          k=[fx, 0., cx, 0., fy, cy, 0., 0., 1.],
                          r=[1., 0., 0., 0., 1., 0., 0., 0., 1.],
                          p=[fx, 0., cx, 0., 0., fy, cy, 0., 0., 0., 1., 0.])
        tf = TransformStamped()
        tf.header.frame_id, tf.child_frame_id = WORLD, OPTICAL
        tf.header.stamp = stamp
        t, q = tf.transform.translation, tf.transform.rotation
        t.x, t.y, t.z = frame.eye
        r = frame.rotation
        # 本套相机视角覆盖的旋转满足 trace > -1。
        q.w = math.sqrt(1.+r.trace())/2.
        q.x, q.y, q.z = ((r[2,1]-r[1,2])/(4*q.w), (r[0,2]-r[2,0])/(4*q.w), (r[1,0]-r[0,1])/(4*q.w))
        return image, info, tf

    def publish_image(self, image, pixels):
        if self.raw.get_subscription_count():
            self.raw.publish(image)
        self.transport.publish(image.header, pixels[:, :, ::-1])

    def send(self, frame, stamp=None):
        image, info, tf = self.messages(frame, stamp or self.get_clock().now().to_msg())
        self.tf.sendTransform(tf)
        self.info.publish(info)
        self.publish_image(image, frame.pixels)
        return image.header
