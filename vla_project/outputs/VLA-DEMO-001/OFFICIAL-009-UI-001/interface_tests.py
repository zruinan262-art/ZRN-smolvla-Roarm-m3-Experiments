"""Local Mock-only interface tests. Does not launch nodes or send controller goals."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import rclpy
from controller_manager_msgs.srv import SwitchController
from moveit_msgs.msg import CollisionObject
from moveit_msgs.srv import ApplyPlanningScene
from shape_msgs.msg import SolidPrimitive
from std_msgs.msg import String
from std_srvs.srv import Trigger
from rclpy.qos import DurabilityPolicy, QoSProfile

mode = sys.argv[1]
rclpy.init()
node = rclpy.create_node("roarm_control_interface_test")
data = {"text": ""}
sub = node.create_subscription(String, "/roarm_task/state",
    lambda msg: data.update(text=msg.data), QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))


def wait(pred, label, seconds=240.0):
    deadline = time.monotonic() + seconds
    initial = data["text"]
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
        if pred():
            print(label, data["text"].replace("\n", " | "), flush=True)
            return
        if (label not in ("initial", "ERROR") and data["text"].startswith("ERROR\n")
                and data["text"] != initial):
            raise RuntimeError(data["text"])
    raise TimeoutError(label + ": " + data["text"])


def call(kind, name, request):
    cli = node.create_client(kind, name)
    assert cli.wait_for_service(timeout_sec=3)
    future = cli.call_async(request)
    rclpy.spin_until_future_complete(node, future, timeout_sec=5)
    answer = future.result()
    assert answer is not None, name
    node.destroy_client(cli)
    return answer


def press(name, expected=True):
    answer = call(Trigger, "/roarm_task/" + name, Trigger.Request())
    print("SERVICE", name, answer.success, answer.message, flush=True)
    assert answer.success is expected, answer.message


def state(name):
    wait(lambda: data["text"].startswith(name+"\n"), name)


def capture(filename):
    window = os.getenv("ROARM_TEST_GUI_WINDOW")
    directory = os.getenv("ROARM_TEST_SCREEN_DIRECTORY")
    if not window or not directory:
        return
    info = subprocess.check_output(["xwininfo", "-id", window], text=True)
    width, height = [re.search(label + r":\s+(\d+)", info).group(1)
                     for label in ("Width", "Height")]
    subprocess.run([sys.executable, str(Path(__file__).with_name("screenshot.py")), window,
                    str(Path(directory)/filename), width, height], check=True)


def prepare():
    press("plan")
    state("PLANNED")
    press("check")
    state("SAFE")


try:
    wait(lambda: bool(data["text"]), "initial", 8)
    if mode in ("repeat", "cycle"):
        for number in range(3 if mode == "repeat" else 1):
            if not data["text"].startswith("READY\n"):
                press("reset")
                state("READY")
            prepare()
            press("start")
            state("EXECUTING")
            press("start", False)
            press("reset", False)
            state("COMPLETED")
            capture(f"cycle-{number+1}-completed.png")
            press("reset")
            state("READY")
            print(f"PASS repeat {number+1}", flush=True)
    elif mode in ("stop", "stop-attached"):
        prepare()
        press("start")
        stage = "move to pick" if mode == "stop" else "lift object"
        wait(lambda: "Current Stage: " + stage in data["text"], stage, 25)
        window = os.getenv("ROARM_TEST_GUI_WINDOW")
        if window:
            x, y = os.environ["ROARM_TEST_STOP_POINT"].split()
            subprocess.run([sys.executable, str(Path(__file__).with_name("gui_input.py")),
                            window, "click", x, y], check=True)
            print("GUI clicked Stop Task", flush=True)
        else:
            press("stop")
        wait(lambda: data["text"].startswith("STOPPED\n"), "STOPPED", 20)
        capture("stop-confirmed.png")
        press("start", False)
        press("reset")
        state("READY")
    elif mode == "stale":
        prepare()
        req = ApplyPlanningScene.Request()
        req.scene.is_diff = True
        obj = CollisionObject()
        obj.id = "object"
        obj.header.frame_id = "world"
        obj.operation = CollisionObject.MOVE
        obj.pose.orientation.w = 1.0
        obj.pose.position.x, obj.pose.position.z = 0.302, 0.175
        req.scene.world.collision_objects.append(obj)
        assert call(ApplyPlanningScene, "/apply_planning_scene", req).success
        press("start")
        state("ERROR")
        assert "changed" in data["text"]
        press("reset")
        state("READY")
    elif mode == "inactive":
        change = SwitchController.Request(deactivate_controllers=["gripper_controller"],
                                          strictness=2)
        assert call(SwitchController, "/controller_manager/switch_controller", change).ok
        try:
            press("plan")
            state("ERROR")
            assert "not active" in data["text"]
        finally:
            change = SwitchController.Request(activate_controllers=["gripper_controller"], strictness=2)
            assert call(SwitchController, "/controller_manager/switch_controller", change).ok
        press("reset")
        state("READY")
    elif mode == "no-safe":
        req = ApplyPlanningScene.Request()
        req.scene.is_diff = True
        obj = CollisionObject()
        obj.id = "test_clearance_probe"
        obj.header.frame_id = "world"
        obj.operation = CollisionObject.ADD
        obj.pose.orientation.w = 1.0
        obj.pose.position.x = .0440217056
        obj.pose.position.y = .0114468546
        obj.pose.position.z = .0701
        obj.primitives.append(SolidPrimitive(type=SolidPrimitive.BOX, dimensions=[.001,.001,.001]))
        from geometry_msgs.msg import Pose
        obj.primitive_poses.append(Pose())
        obj.primitive_poses[0].orientation.w = 1.0
        req.scene.world.collision_objects.append(obj)
        assert call(ApplyPlanningScene, "/apply_planning_scene", req).success
        try:
            press("plan")
            state("PLANNED")
            press("check")
            state("ERROR")
            assert "No candidate passed safety" in data["text"]
            press("start", False)
        finally:
            obj.operation = CollisionObject.REMOVE
            obj.primitives.clear()
            obj.primitive_poses.clear()
            req.scene.world.collision_objects = [obj]
            assert call(ApplyPlanningScene, "/apply_planning_scene", req).success
        press("reset")
        state("READY")
    elif mode == "missing":
        press("plan")
        state("PLANNED")
        evidence = Path(data["text"].split("Evidence Directory:\n")[1].splitlines()[0])
        temporary = evidence.with_name(evidence.name+"-offline-move")
        evidence.rename(temporary)
        try:
            press("check")
            state("ERROR")
            assert "cannot store" in data["text"]
            press("start", False)
        finally:
            temporary.rename(evidence)
        press("reset")
        state("READY")
    elif mode == "unguarded":
        press("start", False)
        press("reset", False)
    else:
        raise ValueError(mode)
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
