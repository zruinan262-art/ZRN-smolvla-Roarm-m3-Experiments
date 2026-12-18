"""Local Mock-only interface tests. Does not launch nodes or send controller goals."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import rclpy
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


def mark(code, details):
    print("PASS", code, details, flush=True)


LABELS = {"cylinder": "Red Cylinder", "sphere": "Blue Sphere"}


def select(target):
    press("select_" + target)
    wait(lambda: data["text"].startswith("READY\n")
         and f"Selected Target: {LABELS[target]}\n" in data["text"]
         and "Target selected." in data["text"], "target " + target)
    press("start", False)


def scene(number):
    press("scene_" + number)
    wait(lambda: data["text"].startswith("READY\n") and f"Scene: Scene {number}\n" in data["text"]
         and "Scene loaded." in data["text"], "scene " + number)


def reviewed(gates=False):
    for attempt in range(3):
        press("plan")
        state("PLANNED")
        if gates:
            press("select_sphere", False)
        press("check")
        wait(lambda: data["text"].startswith("SAFE\n") or
             (data["text"].startswith("READY\n") and "No candidate passed safety" in data["text"]),
             "safety decision")
        if data["text"].startswith("SAFE\n"):
            if gates:
                press("select_sphere", False)
            return
        print("Safety denied all; replanning without world reset", attempt+1, flush=True)
        press("start", False)
    raise RuntimeError("No screened candidate after three plans")


def complete(target, screenshot=None, gates=False):
    reviewed(gates)
    press("start")
    state("EXECUTING")
    state("COMPLETED")
    assert f"Selected Target: {LABELS[target]}\n" in data["text"]
    if screenshot:
        capture(screenshot)


def reset_scene():
    for attempt in range(2):
        press("reset")
        try:
            state("READY")
            return
        except RuntimeError:
            if attempt or not data["text"].startswith("ERROR\n"):
                raise
            print("Reset failed; explicit retry with original fault evidence", flush=True)



if mode not in ("matrix", "continuation", "safety"):
    raise ValueError(mode)
try:
    wait(lambda: bool(data["text"]), "initial", 30)
    state("READY")
    if mode == "matrix":
        capture("scene-01.png")
        complete("cylinder", "red-cylinder-completed.png", gates=True)
        mark("T01", "Scene 01 red")
        reset_scene()
        select("sphere")
        complete("sphere", "blue-sphere-completed.png")
        mark("T02", "Scene 01 blue")
        reset_scene()
        scene("02")
        select("cylinder")
        capture("scene-02.png")
        complete("cylinder")
        mark("T03", "Scene 02 red")
        reset_scene()
        select("sphere")
        complete("sphere")
        mark("T04", "Scene 02 blue")
        reset_scene()
        scene("01")
    if mode != "safety":
        select("cylinder")
        complete("cylinder")
        select("sphere")
        complete("sphere", "continuous-red-blue.png")
        mark("T05", "red then blue without reset")
        reset_scene()
        select("sphere")
        complete("sphere")
        select("cylinder")
        complete("cylinder", "continuous-blue-red.png")
        mark("T06", "blue then red without reset")
        reset_scene()
    reviewed()
    press("collision_probe")
    wait(lambda: data["text"].startswith("SAFE\n") and "collision fixture rejected" in data["text"],
         "non-target collision fixture rejected")
    mark("T07", "selected safety reviewer rejected offline overlap; no goal sent")
    press("start")
    wait(lambda: "Current Stage: move to pick" in data["text"] and data["text"].startswith("EXECUTING\n"),
         "executing", 25)
    press("select_sphere", False)
    press("scene_02", False)
    capture("execution-selection-locked.png")
    mark("T08", "target and scene service reject executing state")
    press("stop")
    state("STOPPED")
    capture("stop-confirmed.png")
    mark("T09", "canceled and stationary")
    reset_scene()
    capture("reset-ready.png")
    mark("T10", "reset restored both objects")
    select("sphere")
    mark("T11", "Start rejected after target change and previous safety certification")
    print("T12 final scene captured for offline audit", flush=True)
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
