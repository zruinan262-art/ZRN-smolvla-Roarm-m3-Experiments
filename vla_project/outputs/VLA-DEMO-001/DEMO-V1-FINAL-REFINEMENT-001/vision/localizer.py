"""定位端仅接收检测、CameraInfo 与 TF，不读取渲染器或评分数据。"""
from collections import OrderedDict
import json
import os
from pathlib import Path
import time

import numpy as np
from geometry_msgs.msg import Point, TransformStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformException
from visualization_msgs.msg import Marker, MarkerArray

from geometry import (PRIORS, RADIUS, TABLE_CENTER, TABLE_SIZE, Invalid, camera_matrix,
                      intersection, ray, transform_matrix)
from roarm_vision_interfaces.msg import DetectionFrame, Localization, LocalizationFrame
from wire import CAMERA_TRANSFORM, LOCALIZATION, MARKERS, MAX_AGE, OPTICAL, RESULT, WORLD, stamp_ns


class Localizer(Node):
    def __init__(self):
        super().__init__("plane_localizer")
        self.pending = OrderedDict()
        self.tf_times = OrderedDict()
        self.buffer = Buffer(cache_time=Duration(seconds=3))
        self.last_processed = 0
        self.last_header = None
        directory = os.getenv("ROARM_UI_EVIDENCE")
        self.evidence = Path(directory)/"localization-status.jsonl" if directory else None
        self.create_subscription(DetectionFrame, RESULT, self.detection_callback, 32)
        self.create_subscription(TransformStamped, CAMERA_TRANSFORM, self.tf_callback, 32)
        self.output = self.create_publisher(LocalizationFrame, LOCALIZATION, 32)
        self.marker_pub = self.create_publisher(MarkerArray, MARKERS, 8)
        self.create_timer(.025, self.tick)

    def age(self, stamp):
        return (self.get_clock().now().nanoseconds-stamp)/1e9

    @staticmethod
    def cache(store, key, value):
        store[key] = value
        while len(store) > 64:
            store.popitem(last=False)

    def tf_callback(self, transform):
        if transform.header.frame_id != WORLD or transform.child_frame_id != OPTICAL:
            return
        stamp = stamp_ns(transform.header)
        if not 0 <= self.age(stamp) <= MAX_AGE:
            return
        try:
            transform_matrix(transform.transform)
            self.buffer.set_transform(transform, "vision_tf")
            self.cache(self.tf_times, stamp, True)
        except (Invalid, TransformException):
            self.cache(self.tf_times, stamp, False)

    def detection_callback(self, msg):
        stamp = stamp_ns(msg.header)
        if msg.frame_status != "VALID_FRAME":
            # 乱序心跳不得覆盖更新的有效图像。
            if stamp >= self.last_processed:
                for key in list(self.pending):
                    if key <= stamp:
                        del self.pending[key]
                self.publish(LocalizationFrame(source_header=msg.header, world_frame=WORLD,
                                               frame_status=msg.frame_status))
            return
        if msg.header.frame_id != OPTICAL:
            self.reject(msg, "TF_FRAME_MISMATCH")
        elif msg.camera_info.header != msg.header:
            self.reject(msg, "CAMERA_INFO_MISMATCH")
        elif not 0 <= self.age(stamp) <= MAX_AGE or stamp <= self.last_processed:
            self.reject(msg, "STALE_DETECTION")
        else:
            self.cache(self.pending, stamp, (time.monotonic(), msg))

    def reject(self, msg, status):
        self.publish(LocalizationFrame(source_header=msg.header, world_frame=WORLD, frame_status=status))

    def tick(self):
        for stamp, (received, msg) in list(self.pending.items()):
            if stamp <= self.last_processed:
                del self.pending[stamp]
                continue
            if not 0 <= self.age(stamp) <= MAX_AGE:
                del self.pending[stamp]
                self.reject(msg, "STALE_DETECTION")
                continue
            have_tf = stamp in self.tf_times
            if not have_tf and time.monotonic()-received < .17:
                # An older unmatched image must not hold up a newer exact match.
                continue
            del self.pending[stamp]
            self.last_processed = stamp
            if not have_tf:
                self.reject(msg, "TF_UNAVAILABLE_OR_STALE")
            elif not self.tf_times[stamp]:
                self.reject(msg, "INVALID_TF")
            else:
                self.localize(msg, msg.camera_info)
        if self.last_header is not None and self.age(stamp_ns(self.last_header)) > MAX_AGE:
            header, self.last_header = self.last_header, None
            self.publish(LocalizationFrame(source_header=header, world_frame=WORLD,
                                           frame_status="STALE_LOCALIZATION"))

    def localize(self, msg, info):
        begin = time.perf_counter()
        try:
            k = camera_matrix(info)
            inverse_k = np.linalg.inv(k)
            tf = self.buffer.lookup_transform(WORLD, msg.header.frame_id, Time.from_msg(msg.header.stamp))
            if tf.header.stamp != msg.header.stamp or tf.header.frame_id != WORLD or tf.child_frame_id != OPTICAL:
                raise Invalid("TF_FRAME_MISMATCH")
            matrix = transform_matrix(tf.transform)
        except (Invalid, TransformException, np.linalg.LinAlgError) as error:
            self.reject(msg, str(error) if isinstance(error, Invalid) else "TF_OR_INTRINSICS_UNAVAILABLE")
            return
        result = LocalizationFrame(source_header=msg.header, tf_timestamp=tf.header.stamp, world_frame=WORLD,
                                   frame_status="LOCALIZED_FRAME", camera_k=k.ravel().tolist(),
                                   t_world_camera=matrix.ravel().tolist())
        for detection in msg.detections:
            row = Localization(detection_id=detection.detection_id, color=detection.color, shape=detection.shape,
                               center_u=float(detection.center_u), center_v=float(detection.center_v),
                               estimated_x=float("nan"), estimated_y=float("nan"), estimated_z=float("nan"),
                               localization_method="CONTOUR_CENTROID_RAY_CENTER_HEIGHT")
            try:
                if detection.detection_status != "VALID" or detection.shape not in PRIORS:
                    raise Invalid("UNKNOWN_SHAPE")
                height, z, orientation = PRIORS[detection.shape]
                direction = ray(row.center_u, row.center_v, inverse_k, matrix, info.width, info.height)
                point, parameter = intersection(matrix[:3, 3], direction, z)
                row.estimated_x, row.estimated_y, row.estimated_z = map(float, point)
                row.ray_lambda = float(parameter)
                row.geometry_prior = f"radius={RADIUS:.3f}m;height={height:.3f}m;center_z={z:.3f}m"
                row.orientation_assumption = orientation
                row.localization_status = "VALID"
            except Invalid as error:
                row.localization_status = str(error)
            result.estimates.append(row)
        result.processing_ms = (time.perf_counter()-begin)*1000
        # 定位计算期间可能发生调度延迟，发布前重新校验源帧年龄。
        if not 0 <= self.age(stamp_ns(msg.header)) <= MAX_AGE:
            self.reject(msg, "STALE_LOCALIZATION")
            return
        self.last_header = msg.header
        self.publish(result)

    def publish(self, msg):
        if self.evidence:
            stamp = stamp_ns(msg.source_header)
            with self.evidence.open("a") as output:
                output.write(json.dumps({
                    "source_ns": stamp, "ros_now_ns": self.get_clock().now().nanoseconds,
                    "monotonic_ns": time.monotonic_ns(), "status": msg.frame_status,
                    "tf_seen": self.tf_times.get(stamp),
                    "processing_ms": msg.processing_ms,
                    "estimates": [[item.color,item.shape,item.localization_status]
                                  for item in msg.estimates],
                })+"\n")
        self.output.publish(msg)
        if msg.frame_status != "LOCALIZED_FRAME":
            self.last_header = None
        # DELETEALL 每帧移除旧标记；失效时只保留工作台。
        clear = Marker()
        clear.header.frame_id = WORLD
        clear.action = Marker.DELETEALL
        table = self.marker(1, Marker.CUBE, TABLE_CENTER, TABLE_SIZE, (.48, .48, .43, .88))
        items = [clear, table]
        if msg.frame_status == "LOCALIZED_FRAME":
            tf = np.asarray(msg.t_world_camera).reshape(4, 4)
            eye = tf[:3, 3]
            for i, color in enumerate(((1., .2, .2, 1.), (.2, 1., .2, 1.), (.25, .5, 1., 1.))):
                items.append(self.line(5+i, eye, eye+.070*tf[:3, i], color))
            for i, row in enumerate(msg.estimates):
                if row.localization_status != "VALID":
                    continue
                xyz = (row.estimated_x, row.estimated_y, row.estimated_z)
                height = PRIORS[row.shape][0]
                color = (.99, .14, .19, .56) if row.color == "red" else (.19, .43, 1., .56)
                items.extend([self.line(10+3*i, eye, xyz, (.98, .82, .21, 1.)),
                    self.marker(11+3*i, Marker.CYLINDER if row.shape == "cylinder" else Marker.SPHERE,
                                xyz, (2*RADIUS, 2*RADIUS, height), color),
                    self.center_marker(12+3*i, xyz)])
        self.marker_pub.publish(MarkerArray(markers=items))

    def center_marker(self, identifier, xyz):
        marker = self.marker(identifier, Marker.LINE_LIST, (0,0,0), (.0018,0,0), (1.,1.,1.,1.))
        for axis in np.eye(3):
            for endpoint in (np.asarray(xyz)-.014*axis, np.asarray(xyz)+.014*axis):
                marker.points.append(Point(x=float(endpoint[0]), y=float(endpoint[1]), z=float(endpoint[2])))
        return marker

    @staticmethod
    def marker(identifier, kind, xyz, sizes, rgba):
        marker = Marker()
        marker.header.frame_id = WORLD
        marker.ns, marker.id, marker.type = "estimated", identifier, kind
        marker.pose.orientation.w = 1.
        marker.pose.position.x, marker.pose.position.y, marker.pose.position.z = map(float, xyz)
        marker.scale.x, marker.scale.y, marker.scale.z = map(float, sizes)
        marker.color.r, marker.color.g, marker.color.b, marker.color.a = rgba
        marker.lifetime = Duration(seconds=.55).to_msg()
        return marker

    def line(self, identifier, a, b, rgba):
        marker = self.marker(identifier, Marker.LINE_LIST, (0, 0, 0), (.0025, 0, 0), rgba)
        marker.points = [Point(x=float(x), y=float(y), z=float(z)) for x,y,z in (a,b)]
        return marker
