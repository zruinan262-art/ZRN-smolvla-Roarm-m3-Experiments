"""Local Mock-only interface tests. Does not launch nodes or send controller goals."""
import os
import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import rclpy
from std_msgs.msg import String
from std_srvs.srv import Trigger
from action_msgs.msg import GoalStatusArray
from moveit_msgs.srv import GetPlanningScene
from roarm_task_control.srv import TaskCommand
from rclpy.qos import DurabilityPolicy, QoSProfile
from moveit_msgs.msg import PlanningScene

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


def scene(number):
    press("scene_" + number)
    wait(lambda: data["text"].startswith("READY\n") and f"Scene: Scene {number}\n" in data["text"]
         and "Scene loaded." in data["text"], "scene " + number)


def reset_scene():
    for attempt in range(2):
        previous = int(field("Scene Version"))
        press("reset")
        try:
            wait(lambda: data["text"].startswith("READY\nScene reset.")
                 and int(field("Scene Version")) > previous, "reset READY")
            return
        except RuntimeError:
            if attempt or not data["text"].startswith("ERROR\n"):
                raise
            print("Reset failed; explicit retry with original fault evidence", flush=True)



# 保留从 Action 状态流收到的所有 UUID，包含已终止的短时目标。
goals = set()
streams = {}
attachments = set()
for route in ("hand", "gripper", "execute_task_solution"):
    def record(msg, channel=route):
        streams[channel] = True
        goals.update((channel, bytes(item.goal_info.goal_id.uuid).hex())
                     for item in msg.status_list)

    node.create_subscription(GoalStatusArray, f"/_roarm_control/{route}/_action/status",
                             record, QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))


def record_scene(msg):
    attachments.update(x.object.id for x in msg.robot_state.attached_collision_objects)


node.create_subscription(PlanningScene, "/monitored_planning_scene", record_scene, 10)


def field(name):
    return re.search(rf"^{re.escape(name)}: (.*)$", data["text"], re.M)[1]


def context():
    return int(field("Scene Version")), int(field("Authorization"))


def command(operation, text, expected=True, version=None, authorization=None):
    current_version, current_auth = context()
    request = TaskCommand.Request(operation=operation, text=text,
                                  scene_version=current_version if version is None else version,
                                  authorization=current_auth if authorization is None else authorization)
    answer = call(TaskCommand, "/roarm_task/task_command", request)
    print("COMMAND", operation, repr(text), request.scene_version, request.authorization,
          answer.accepted, answer.status, flush=True)
    assert answer.accepted is expected, answer.status
    return answer.status


def wait_command(raw, status, previous):
    encoded = base64.b64encode(raw.encode()).decode()
    wait(lambda: context()[1] > previous and field("Command Data") == encoded
         and field("Match Status") == status
         and data["text"].splitlines()[0] in ("READY", "COMPLETED", "SAFE"),
         status, 35)


def snapshot():
    request = GetPlanningScene.Request()
    request.components.components = 0x3ff
    value = call(GetPlanningScene, "/get_planning_scene", request).scene
    for obj in value.world.collision_objects:
        obj.header.stamp.sec = 0
        obj.header.stamp.nanosec = 0
    return (value.world, value.robot_state.attached_collision_objects,
            value.robot_state.joint_state.name, value.robot_state.joint_state.position)


def spin_for(seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.05)


def no_motion(case, before):
    baseline, action_ids, attached = before
    spin_for(0.25)
    current = snapshot()
    assert current[:3] == baseline[:3] and not current[1]
    assert goals == action_ids and attachments == attached, (case, goals-action_ids, attachments-attached)
    joint_delta = max(abs(a-b) for a, b in zip(baseline[3], current[3]))
    assert joint_delta <= 0.0001, (case, joint_delta)
    print("NO_MOTION", case, "new_action_uuids=0 attachment_changes=0",
          f"max_joint_delta_rad={joint_delta:.8f}", flush=True)


def motion_baseline():
    return snapshot(), goals.copy(), attachments.copy()


def mark(case, details):
    print("PASS", case, details, flush=True)


POSITIVES = [
    ("抓取红色圆柱体", "red_cylinder", "red", "cylinder"),
    ("抓取蓝色球体", "blue_sphere", "blue", "sphere"),
    ("抓取红色物体", "red_cylinder", "red", "-"),
    ("抓取蓝色物体", "blue_sphere", "blue", "-"),
    ("抓取圆柱体", "red_cylinder", "-", "cylinder"),
    ("抓取球体", "blue_sphere", "-", "sphere"),
    ("把红色圆柱体放到目标区域", "red_cylinder", "red", "cylinder"),
    ("Pick the red cylinder", "red_cylinder", "red", "cylinder"),
    ("Pick the blue sphere", "blue_sphere", "blue", "sphere"),
    ("Pick the red object", "red_cylinder", "red", "-"),
    ("Pick the blue object", "blue_sphere", "blue", "-"),
    ("Pick the cylinder", "red_cylinder", "-", "cylinder"),
    ("Pick the sphere", "blue_sphere", "-", "sphere"),
    ("Pick and place the red cylinder", "red_cylinder", "red", "cylinder"),
    ("  PICK   THE BLUE BALL!  ", "blue_sphere", "blue", "sphere"),
    (" 抓取 蓝色 球。 ", "blue_sphere", "blue", "sphere"),
]
NEGATIVES = [
    ("", "EMPTY_COMMAND"), ("抓取物体", "AMBIGUOUS_TARGET"),
    ("抓取绿色球体", "INVALID_SYNTAX"), ("抓取红色球体", "TARGET_NOT_FOUND"),
    ("抓取蓝色圆柱体", "TARGET_NOT_FOUND"), ("不要抓取红色圆柱体", "INVALID_SYNTAX"),
    ("不要抓取蓝色球体", "INVALID_SYNTAX"),
    ("同时抓取红色圆柱体和蓝色球体", "INVALID_SYNTAX"),
    ("抓取红色圆柱体或者蓝色球体", "INVALID_SYNTAX"),
    ("把机械臂移动到任意位置", "INVALID_SYNTAX"),
    ("Throw the blue sphere", "INVALID_SYNTAX"),
    ("抓取红色蓝色圆柱体", "INVALID_SYNTAX"),
    ("抓取红色圆柱体球体", "INVALID_SYNTAX"),
    ("Do not pick the blue sphere", "INVALID_SYNTAX"),
]


def reject_text(case, raw, status):
    baseline = motion_baseline()
    _, auth = context()
    command("prepare", raw)
    wait_command(raw, status, auth)
    press("start", False)
    assert command("start", raw, False) == "STALE_COMMAND_OR_AUTHORIZATION"
    no_motion(case, baseline)
    mark(case, status)


def parsing_matrix():
    baseline = motion_baseline()
    press("start", False)
    no_motion("N00", baseline)
    mark("N00", "start without safety")
    for i, (raw, target, color, shape) in enumerate(POSITIVES, 1):
        _, auth = context()
        baseline = motion_baseline()
        command("parse", raw)
        wait_command(raw, "MATCHED", auth)
        assert field("Parsed Action") == "PICK_AND_PLACE" and field("Matched Object") == target
        assert (field("Parsed Color"), field("Parsed Shape")) == (color, shape)
        no_motion(f"P{i:02d}", baseline)
        mark(f"P{i:02d}", target)
        if i in (1, 8):
            capture("parsed-chinese.png" if i == 1 else "parsed-english.png")
    for i, (raw, status) in enumerate(NEGATIVES, 1):
        reject_text(f"N{i:02d}", raw, status)
        if status == "AMBIGUOUS_TARGET":
            capture("ambiguous-rejected.png")


def reviewed(raw, target, repeat=False):
    for attempt in range(3):
        baseline = motion_baseline()
        _, auth = context()
        command("prepare", raw)
        if repeat:
            assert command("prepare", raw, False).startswith("BUSY_")
            mark("N15", "duplicate Prepare rejected")
            repeat = False
        wait(lambda: context()[1] > auth and (data["text"].startswith("SAFE\n") or
             data["text"].startswith("READY\nNo candidate passed safety")), "prepare verdict")
        no_motion("prepare", baseline)
        if data["text"].startswith("SAFE\n"):
            assert field("Matched Object") == target
            return context()
        press("start", False)
        print("RETRY screened replan", attempt+1, flush=True)
    raise RuntimeError("No screened candidate after three plans")


def complete(case, raw, target, screenshot=None, repeat=False):
    version, auth = reviewed(raw, target, repeat)
    if case == "T01":
        capture("prepare-safe-awaiting-start.png")
    task = data["text"].split("Evidence Directory:\n", 1)[1].splitlines()[0]
    command("start", raw, version=version, authorization=auth)
    state("EXECUTING")
    state("COMPLETED")
    assert field("Selected Target") == {"red_cylinder":"Red Cylinder", "blue_sphere":"Blue Sphere"}[target]
    if screenshot:
        capture(screenshot)
    mark(case, json.dumps({"task": Path(task).name, "text": raw, "target": target,
                           "scene_version": version}, ensure_ascii=False))


RED, BLUE = "red_cylinder", "blue_sphere"
RED_TEXT, BLUE_TEXT = "抓取红色圆柱体", "抓取蓝色球体"


def safety_matrix():
    baseline = motion_baseline()
    command("prepare", RED_TEXT)
    state("PLANNING")
    press("stop")
    state("STOPPED")
    press("start", False)
    no_motion("S01", baseline)
    mark("S01", "planning stop")
    reset_scene()

    baseline = motion_baseline()
    command("prepare", RED_TEXT)
    state("CHECKING")
    press("stop")
    state("STOPPED")
    press("start", False)
    no_motion("S02", baseline)
    mark("S02", "screening stop")
    reset_scene()

    version, auth = reviewed(RED_TEXT, RED)
    baseline = motion_baseline()
    assert command("start", BLUE_TEXT, False) == "STALE_COMMAND_OR_AUTHORIZATION"
    press("scene_02", False)
    command("edit", BLUE_TEXT)
    wait_command(BLUE_TEXT, "UNPARSED", auth)
    assert command("start", RED_TEXT, False, version=version,
                   authorization=auth) == "STALE_COMMAND_OR_AUTHORIZATION"
    press("start", False)
    no_motion("N16", baseline)
    mark("N16", "edit revokes SAFE and scene switch while SAFE is rejected")
    scene("02")
    baseline = motion_baseline()
    assert command("prepare", RED_TEXT, False, version=version) == "STALE_SCENE_VERSION"
    assert command("start", RED_TEXT, False, version=version,
                   authorization=auth) == "STALE_COMMAND_OR_AUTHORIZATION"
    no_motion("N17", baseline)
    mark("N17", "previous version rejected after scene switch")

    version, auth = reviewed(BLUE_TEXT, BLUE)
    press("collision_probe")
    wait(lambda: data["text"].startswith("SAFE\n") and "collision fixture rejected" in data["text"],
         "non-target collision fixture rejected")
    mark("S03", "offline forced non-target collision rejected")
    command("start", BLUE_TEXT, version=version, authorization=auth)
    wait(lambda: "Current Stage: move to pick" in data["text"] and data["text"].startswith("EXECUTING\n"),
         "running for stop", 30)
    assert command("edit", RED_TEXT, False) == "BUSY_EXECUTING"
    assert command("prepare", RED_TEXT, False) == "BUSY_EXECUTING"
    press("select_cylinder", False)
    press("scene_01", False)
    mark("N18", "command, target and scene locked during execution")
    press("stop")
    state("STOPPED")
    capture("stop-confirmed.png")
    mark("S04", "controller cancellation and settling")
    reset_scene()
    capture("reset-ready.png")
    _, auth = context()
    command("parse", BLUE_TEXT)
    wait_command(BLUE_TEXT, "MATCHED", auth)
    assert field("Matched Object") == BLUE
    mark("S05", "text operation after checked reset")
    press("select_cylinder")
    wait(lambda: "Selected Target: Red Cylinder\n" in data["text"]
         and data["text"].startswith("READY\n"), "manual selection")
    press("plan")
    state("PLANNED")
    press("check")
    state("SAFE")
    assert field("Match Status") == "UNPARSED"
    press("reset")
    state("READY")
    mark("S06", "manual Select / Plan / Check and revoke via reset")


try:
    wait(lambda: bool(data["text"]), "initial", 40)
    state("READY")
    reset_scene()
    assert set(streams) == {"hand", "gripper", "execute_task_solution"}, streams
    if mode in ("matrix", "parsing"):
        parsing_matrix()
    if mode in ("matrix", "runs"):
        complete("T01", RED_TEXT, RED, "red-cylinder-completed.png", repeat=True)
        reset_scene()
        complete("T02", BLUE_TEXT, BLUE, "blue-sphere-completed.png")
        reset_scene()
        scene("02")
        complete("T03", "Pick the red cylinder", RED)
        reset_scene()
        complete("T04", "Pick the blue sphere", BLUE)
        reset_scene()
        scene("01")
        complete("T05a", "抓取红色物体", RED)
        reject_text("N19", RED_TEXT, "TARGET_NOT_FOUND")
        complete("T05b", "抓取球体", BLUE, "continuous-red-blue.png")
        reset_scene()
        complete("T06a", "Pick the sphere", BLUE)
        complete("T06b", "Pick the cylinder", RED, "continuous-blue-red.png")
    if mode in ("matrix", "safety"):
        reset_scene()
        safety_matrix()
    print("MATRIX_COMPLETE", mode, flush=True)
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
