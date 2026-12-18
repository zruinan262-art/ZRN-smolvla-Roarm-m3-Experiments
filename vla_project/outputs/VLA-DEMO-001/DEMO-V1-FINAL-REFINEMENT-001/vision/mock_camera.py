"""图像端独立维护 Mock 世界。规划估计只在实际附着/释放事件用于运动学约束。"""
import copy
import json
import math
import os
from pathlib import Path

from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import Pose, PoseArray, TransformStamped
from moveit_msgs.msg import PlanningScene
import numpy as np
import signal
import rclpy
from rclpy.signals import SignalHandlerOptions
from rosidl_runtime_py.convert import message_to_ordereddict
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from std_srvs.srv import SetBool, Trigger

from camera import Camera, make_frame
from catalog import OBJECTS, OBSTACLES, layout
from roarm_task_control.srv import TaskCommand
from image_evidence import Evidence
from feedback_fk import chain_from_urdf, fk, pose_matrix
from render import render
from wire import CAMERA_TRANSFORM

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT/"acceptance.json").read_text())


def quaternion(rotation):
    """用最大对角元素选择稳定的矩阵转四元数分支。"""
    r = np.asarray(rotation)
    if r.trace() > 0.:
        w = math.sqrt(1.+r.trace())/2.
        return ((r[2,1]-r[1,2])/(4*w), (r[0,2]-r[2,0])/(4*w), (r[1,0]-r[0,1])/(4*w), w)
    i = int(np.argmax(np.diag(r)))
    j, k = (i+1)%3, (i+2)%3
    q = np.zeros(4)
    q[i] = math.sqrt(1.+r[i,i]-r[j,j]-r[k,k])/2.
    q[j], q[k] = (r[j,i]+r[i,j])/(4*q[i]), (r[k,i]+r[i,k])/(4*q[i])
    q[3] = (r[k,j]-r[j,k])/(4*q[i])
    return q


class MockCamera(Camera):
    def __init__(self):
        super().__init__()
        self.variant = "normal"
        self.scene_two = False
        self.frame = make_frame()
        self.objects = layout("pick", False)
        self.mode = "pick"
        self.chain = chain_from_urdf(ROOT/"fk-model.urdf")
        self.joints = {}
        self.attached = {}
        self.release_feedback = {}
        self.finished_gripper_goals = set()
        self.last_release = None
        self.healthy = True
        self.last_image = None
        self.images = Evidence("camera")
        self.camera_transform = self.create_publisher(TransformStamped, CAMERA_TRANSFORM, 32)
        self.truth = self.create_publisher(PoseArray, "/roarm_evaluation/mock_truth", 8)
        self.create_subscription(PlanningScene, "/monitored_planning_scene", self.observe, 24)
        self.create_subscription(JointState, "/joint_states", self.joint_state, 24)
        self.create_subscription(GoalStatusArray, "/_roarm_control/gripper/_action/status",
            self.gripper_status, QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_service(TaskCommand, "/roarm_vision/mock/layout", self.layout)
        self.create_service(SetBool, "/roarm_vision/mock/reset", self.reset)
        self.create_service(Trigger, "/roarm_vision/mock/lifecycle", self.lifecycle)
        for mode in ("normal","f07","f08","off","stale","no_info","no_tf","unknown","ambiguous",
                     "missing","shift_target","shift_other","hidden_shift"):
            if os.getenv("ROARM_MULTI_TEST"):
                self.create_service(Trigger, "/roarm_vision/test/"+mode,
                                    lambda req,res,key=mode: self.fixture(key,res))
        self.create_timer(1/15, self.emit)
        self.refresh()
        self.log("initial")

    def log(self, reason, **kwargs):
        entry = dict(event=reason, stamp_ns=self.get_clock().now().nanoseconds,
                     scene=2 if self.scene_two else 1, objects=self.objects, **kwargs)
        with (Path(os.environ["ROARM_UI_EVIDENCE"])/"mock-world.jsonl").open("a") as out:
            print(json.dumps(entry), file=out)

    def fixture(self, mode, response):
        if self.attached:
            response.message = "Attached Mock object: fixture denied"
            return response
        self.variant = mode
        self.refresh()
        response.success = True
        return response

    def load(self, second, mode):
        self.scene_two = second
        self.mode = mode
        self.objects = layout(mode, second)
        self.healthy = True
        self.release_feedback.clear()
        self.last_release = None
        self.last_image = None
        self.refresh()
        self.log("reset", layout=mode)

    def layout(self, req, res):
        if self.attached or req.operation not in ("pick", "sort", *OBSTACLES) or req.text not in ("1", "2"):
            res.status = "Layout change requires detached Mock objects and a valid layout"
            return res
        self.load(req.text == "2", req.operation)
        res.accepted = True
        res.status = str(self.get_clock().now().nanoseconds)
        return res

    def reset(self, req, res):
        if self.attached:
            res.message = "Reset requires detached Mock objects"
            return res
        self.load(req.data, self.mode)
        res.message = str(self.get_clock().now().nanoseconds)
        res.success = True
        return res

    def refresh(self):
        objects = copy.deepcopy(self.objects)
        for index, offset in self.attached.items():
            try:
                transform = fk(self.chain, self.joints) @ offset
            except KeyError:
                return False
            objects[index]["center"] = transform[:3,3].tolist()
            objects[index]["rotation"] = transform[:3,:3].tolist()
        if self.mode in OBSTACLES:
            center, dimensions = OBSTACLES[self.mode]
            objects.append({"shape":"box", "color":"orange", "center": list(center),
                            "half": [length/2 for length in dimensions]})
        if self.variant == "unknown":
            objects = make_frame("V10").objects
        elif self.variant == "ambiguous":
            objects = make_frame("V04").objects
        elif self.variant == "missing":
            objects = objects[:1]
        elif self.variant in ("shift_target","shift_other"):
            index = 0 if self.variant == "shift_target" else 1
            if len(objects) == 2:
                objects[index]["center"][0] += .013
        self.frame.pixels = render("V01", objects, self.frame.eye, self.frame.rotation, self.frame.intrinsics)
        return True

    def joint_state(self, msg):
        self.joints.update(zip(msg.name, msg.position))

    def lifecycle(self, _req, res):
        if self.healthy and self.last_release is not None and not self.attached:
            idx, ns = self.last_release
            res.success = True
            res.message = f"{OBJECTS[idx][0]} {ns}"
        else:
            res.message = "No verified release"
        return res

    def gripper_status(self, msg):
        for status in msg.status_list:
            goal = bytes(status.goal_info.goal_id.uuid)
            if status.status != GoalStatus.STATUS_SUCCEEDED or goal in self.finished_gripper_goals:
                continue
            self.finished_gripper_goals.add(goal)
            for idx in self.attached:
                # 夹爪释放终态出现在放置停顿内，早于后续撤离轨迹。
                self.release_feedback[idx] = (dict(self.joints), self.get_clock().now().nanoseconds, goal.hex())

    @staticmethod
    def index(object_id):
        return next((i for i, item in enumerate(OBJECTS) if item[0] == object_id), None)

    def observe(self, msg):
        if msg.is_diff or not self.healthy:
            return
        attachments = {}
        for body in msg.robot_state.attached_collision_objects:
            idx = self.index(body.object.id)
            if idx is None or body.link_name != "hand_tcp" or len(body.object.primitive_poses)!=1:
                self.healthy = False
                self.log("unknown_attachment")
                return
            attachments[idx] = pose_matrix(message_to_ordereddict(body.object.pose)) @ pose_matrix(
                message_to_ordereddict(body.object.primitive_poses[0]))
        old = set(self.attached)
        for idx, constraint in self.attached.items():
            if idx in attachments:
                continue
            obj = next((o for o in msg.world.collision_objects if self.index(o.id)==idx), None)
            if obj is None:
                return
            try:
                if idx in self.release_feedback:
                    positions, feedback_ns, release_goal = self.release_feedback.pop(idx)
                else:
                    positions = dict(self.joints)
                    feedback = msg.robot_state.joint_state
                    positions.update(zip(feedback.name,feedback.position))
                    feedback_ns, release_goal = self.get_clock().now().nanoseconds, None
                measured_tf = fk(self.chain,positions)@constraint
                release_tf = pose_matrix(message_to_ordereddict(obj.pose)) @ pose_matrix(
                    message_to_ordereddict(obj.primitive_poses[0]))
                inferred, release = measured_tf[:3,3], release_tf[:3,3]
                discrepancy = float(np.linalg.norm(inferred-release))
                relative = measured_tf[:3,:3].T@release_tf[:3,:3]
                angular = math.acos(np.clip((relative.trace()-1.)/2.,-1.,1.))
                if discrepancy > .001 or angular > .01 or not np.isfinite(inferred).all():
                    raise ValueError(f"FK release disagreement {discrepancy} m")
                self.objects[idx]["center"] = inferred.tolist()
                self.objects[idx]["rotation"] = measured_tf[:3,:3].tolist()
                self.log("release", track=idx, mock_release=release.tolist(), fk_release=inferred.tolist(),
                         disagreement_m=discrepancy, rotation_disagreement_rad=angular,
                         feedback_stamp_ns=feedback_ns, release_gripper_goal=release_goal)
                self.last_release = (idx,self.get_clock().now().nanoseconds)
            except (ValueError, KeyError, IndexError) as error:
                self.healthy = False
                self.log("release_error", detail=str(error))
                return
        self.attached = attachments
        if old != set(attachments):
            if attachments:
                self.log("attach", tracks=sorted(attachments), observation="rendered with measured FK")
            self.refresh()

    def emit(self):
        now = self.get_clock().now().to_msg()
        if self.healthy:
            truth = PoseArray()
            truth.header.frame_id = "world"
            truth.header.stamp = now
            for idx, item in enumerate(self.objects):
                pose = Pose()
                try:
                    if idx in self.attached:
                        transform = fk(self.chain,self.joints)@self.attached[idx]
                        center, rotation = transform[:3,3], transform[:3,:3]
                    else:
                        center, rotation = item["center"], item.get("rotation", np.eye(3))
                except KeyError:
                    break
                pose.position.x, pose.position.y, pose.position.z = center
                if self.variant == "hidden_shift" and idx == 1:
                    pose.position.x += .013
                if self.variant == ("shift_target" if idx == 0 else "shift_other"):
                    pose.position.x += .013
                pose.orientation.x, pose.orientation.y, pose.orientation.z, pose.orientation.w = quaternion(rotation)
                truth.poses.append(pose)
            if len(truth.poses) == len(self.objects):
                self.truth.publish(truth)
        if not self.healthy or self.variant == "off":
            return
        if self.attached and not self.refresh():
            return
        if self.variant != "stale" or self.last_image is None:
            self.last_image = now
        image, info, tf = self.messages(self.frame, self.last_image)
        if self.variant != "no_tf":
            self.camera_transform.publish(tf)
            self.tf.sendTransform(tf)
        if self.variant != "no_info":
            self.info.publish(info)
        self.publish_image(image, self.frame.pixels)
        self.images.record(image.header, self.frame.pixels[:,:,::-1])


def main():
    signal.signal(signal.SIGINT, signal.default_int_handler)
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = MockCamera()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
