"""验证真实 ROS 消息和 MoveIt 场景，并保存同时间戳的图像对。"""
import json
import math
from pathlib import Path
import time

import cv2
import rclpy
from cv_bridge import CvBridge
from moveit_msgs.srv import GetPlanningScene
from rclpy.qos import qos_profile_sensor_data
from roarm_vision_interfaces.msg import DetectionFrame, LocalizationFrame
from sensor_msgs.msg import Image

from catalog import OBJECTS
from wire import LOCALIZATION, RAW, RESULT, ROOT, stamp_ns


class SceneVerifier:
    def __init__(self, node, directory):
        self.node = node
        self.directory = Path(directory)
        self.bridge = CvBridge()
        self.frames = [dict() for _ in range(4)]
        for index, (kind, topic) in enumerate((
            (Image, RAW), (Image, ROOT+"/annotated"), (DetectionFrame, RESULT),
            (LocalizationFrame, LOCALIZATION),
        )):
            node.create_subscription(kind, topic, lambda msg, i=index: self.receive(i, msg),
                                     qos_profile_sensor_data)
        self.client = node.create_client(GetPlanningScene, "/get_planning_scene")

    def receive(self, index, message):
        header = message.source_header if index == 3 else message.header
        queue = self.frames[index]
        queue[stamp_ns(header)] = message
        if len(queue) > 12:
            del queue[min(queue)]

    def verify(self, label, obstacle=False, after=0):
        assert self.client.wait_for_service(timeout_sec=4)
        request = GetPlanningScene.Request()
        request.components.components = 0x3ff
        reply = self.client.call_async(request)
        rclpy.spin_until_future_complete(self.node, reply, timeout_sec=5.)
        scene = reply.result().scene
        world = {obj.id: obj for obj in scene.world.collision_objects}
        expected = {key for key, _, _ in OBJECTS}
        assert set(world) == expected | {"table"} | ({"static_obstacle"} if obstacle else set())
        assert not scene.robot_state.attached_collision_objects
        until = time.monotonic()+8.
        while time.monotonic() < until:
            rclpy.spin_once(self.node, timeout_sec=.1)
            shared = set(self.frames[0]).intersection(*self.frames[1:])
            for timestamp in sorted(shared, reverse=True):
                age = (self.node.get_clock().now().nanoseconds-timestamp)/1e9
                if timestamp<=after or not 0 <= age <= .45:
                    continue
                raw, annotated, detection, localized = (store[timestamp] for store in self.frames)
                if localized.frame_status != "LOCALIZED_FRAME":
                    continue
                return self.save(label, timestamp, raw, annotated, detection, localized, world, scene)
        raise TimeoutError("No complete same-stamp RGB, Detection and TF pair for " + label)

    def save(self, label, timestamp, raw, annotated, detection, localized, world, scene):
        assert raw.header == annotated.header == detection.header == localized.source_header
        assert localized.tf_timestamp == raw.header.stamp
        assert (raw.width,raw.height) == (annotated.width,annotated.height) == (512,352)
        assert len(detection.detections) == len(localized.estimates) == 4
        detections = {item.detection_id:item for item in detection.detections}
        estimates = {item.detection_id:item for item in localized.estimates}
        colors = {item.id:item.color for item in scene.object_colors}
        rows = []
        for key, color, shape in OBJECTS:
            index = int(key[-3:])
            d, o = detections[index], estimates[index]
            assert (d.color,d.shape,d.detection_status) == (color,shape,"VALID")
            assert (o.color,o.shape,o.localization_status) == (color,shape,"VALID")
            x,y,w,h = d.bounding_box
            assert 0 < x <= d.center_u < x+w <= raw.width
            assert 0 < y <= d.center_v < y+h <= raw.height
            body = world[key]
            assert len(body.primitives) == 1 and body.primitives[0].type == (2 if shape=="sphere" else 3)
            assert (colors[key].r, colors[key].b) == ((1.,0.) if color=="red" else (0.,1.))
            pos = body.pose.position
            delta = math.hypot(pos.x-o.estimated_x, pos.y-o.estimated_y)
            assert delta <= .005 and abs(pos.z-o.estimated_z)<=.001, (key,delta)
            rows.append({"id":key, "color":color, "shape":shape, "box_px":[int(v) for v in d.bounding_box],
                         "moveit_xyz_m":[pos.x,pos.y,pos.z],
                         "vision_xyz_m":[o.estimated_x,o.estimated_y,o.estimated_z],
                         "vision_scene_xy_delta_mm":delta*1000})
        for suffix, image in (("rgb",raw),("detection",annotated)):
            assert cv2.imwrite(str(self.directory/f"{label}-{suffix}.png"),
                               self.bridge.imgmsg_to_cv2(image,"bgr8"))
        (self.directory/f"{label}.json").write_text(json.dumps({"stamp_ns":timestamp,
          "resolution":[raw.width,raw.height], "objects":rows},indent=2))
        return rows
