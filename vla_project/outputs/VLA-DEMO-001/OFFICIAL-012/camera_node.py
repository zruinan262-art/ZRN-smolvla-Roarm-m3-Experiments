"""独立图像发布进程，传输内容限于成像与相机标定。"""
import math

from cv_bridge import CvBridge
from geometry_msgs.msg import TransformStamped
from rclpy.node import Node
from sensor_msgs.msg import CameraInfo, Image
from std_srvs.srv import SetBool
from tf2_ros import StaticTransformBroadcaster

from render import CX, CY, EYE, FOCAL, FRAME, HEIGHT, ROTATION, WIDTH, render
from wire import INFO, RAW, ROOT


class Camera(Node):
    def __init__(self, case, encoding, matrix=False):
        super().__init__("synthetic_rgb_camera")
        self.frame = render(case)
        self.encoding = encoding
        self.matrix = matrix
        self.bridge = CvBridge()
        self.image = self.create_publisher(Image, RAW, 8)
        self.info = self.create_publisher(CameraInfo, INFO, 8)
        self.enabled = True
        self.replay = False
        self.previous = None
        if matrix:
            self.create_service(SetBool, ROOT+"/test/pause", self.pause)
            self.create_service(SetBool, ROOT+"/test/replay", self.set_replay)
        self.tf = StaticTransformBroadcaster(self)
        transform = TransformStamped()
        transform.header.frame_id = "world"
        transform.header.stamp = self.get_clock().now().to_msg()
        transform.child_frame_id = FRAME
        transform.transform.translation.x, transform.transform.translation.y, transform.transform.translation.z = EYE
        r = ROTATION
        # 此固定旋转的迹为正，直接从旋转矩阵得到四元数。
        w = math.sqrt(1.+r.trace())/2.
        transform.transform.rotation.w = w
        transform.transform.rotation.x = (r[2, 1]-r[1, 2])/(4*w)
        transform.transform.rotation.y = (r[0, 2]-r[2, 0])/(4*w)
        transform.transform.rotation.z = (r[1, 0]-r[0, 1])/(4*w)
        self.tf.sendTransform(transform)
        self.create_timer(1/15, self.publish_frame)

    def pause(self, request, response):
        self.enabled = not request.data
        response.success = True
        return response

    def set_replay(self, request, response):
        self.replay = request.data
        response.success = True
        return response

    def publish_frame(self):
        if not self.enabled:
            return
        # 矩阵等图像、标定订阅均发现后才开始计时，避免启动时丢失证据。
        if self.matrix and (self.image.get_subscription_count() < 3 or
                            self.info.get_subscription_count() < 2):
            return
        if not self.replay or self.previous is None:
            self.previous = self.get_clock().now().to_msg()
        pixels = self.frame if self.encoding == "rgb8" else self.frame[:, :, ::-1].copy()
        msg = self.bridge.cv2_to_imgmsg(pixels, encoding=self.encoding)
        msg.header.frame_id = FRAME
        msg.header.stamp = self.previous
        info = CameraInfo()
        info.header = msg.header
        info.width, info.height = WIDTH, HEIGHT
        info.distortion_model = "plumb_bob"
        info.d = [0.]*5
        info.k = [FOCAL, 0., CX, 0., FOCAL, CY, 0., 0., 1.]
        info.r = [1., 0., 0., 0., 1., 0., 0., 0., 1.]
        info.p = [FOCAL, 0., CX, 0., 0., FOCAL, CY, 0., 0., 0., 1., 0.]
        self.info.publish(info)
        self.image.publish(msg)
