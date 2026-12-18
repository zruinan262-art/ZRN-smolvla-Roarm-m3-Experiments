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
from rcl_interfaces.srv import GetParameters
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


def select(target):
    press("select_" + target.lower())
    wait(lambda: data["text"].startswith("READY\n") and f"Target Object: {target}\n" in data["text"],
         "verified target " + target)
    press("start", False)


def complete(target, screenshot=None, gates=False):
    press("plan")
    state("PLANNED")
    alternate = "sphere" if target == "Cylinder" else "cylinder"
    if gates:
        press("select_" + alternate, False)
        mark("T09", "PLANNED rejects switching")
    press("check")
    state("SAFE")
    if gates:
        press("select_" + alternate, False)
        mark("T10", "SAFE rejects switching")
    press("start")
    state("EXECUTING")
    state("COMPLETED")
    assert f"Target Object: {target}\n" in data["text"]
    if screenshot:
        capture(screenshot)


def reset_scene():
    press("reset")
    state("READY")


if mode != "matrix":
    raise ValueError(mode)
try:
    wait(lambda: bool(data["text"]), "initial", 30)
    state("READY")
    assert "Target Object: Cylinder\n" in data["text"]
    timing = call(GetParameters, "/move_group/get_parameters", GetParameters.Request(names=[
        "trajectory_execution.allowed_goal_duration_margin",
        "trajectory_execution.execution_duration_monitoring",
    ]))
    assert timing.values[0].double_value == 2.5 and timing.values[1].bool_value
    print("MOCK execution duration monitoring enabled; margin 2.5 s", flush=True)
    capture("cylinder-selected.png")
    complete("Cylinder", "cylinder-completed.png", gates=True)
    mark("T01", "Cylinder complete")
    reset_scene()
    mark("T02", "Reset to READY")
    select("Sphere")
    capture("sphere-selected.png")
    mark("T03", "Sphere verified")
    complete("Sphere", "sphere-completed.png")
    mark("T04", "Sphere complete")
    reset_scene()
    mark("T05", "Reset to READY")
    select("Cylinder")
    mark("T06", "Cylinder verified")
    complete("Cylinder")
    mark("T07", "Cylinder complete")
    reset_scene()
    select("Sphere")
    complete("Sphere")
    mark("T08", "Sphere selected and complete")
    reset_scene()
    prepare()
    press("start")
    wait(lambda: "Current Stage: move to pick" in data["text"] and data["text"].startswith("EXECUTING\n"),
         "executing, move to pick", 25)
    press("select_cylinder", False)
    capture("executing-switch-disabled.png")
    mark("T11", "executing switch rejected by server")
    press("stop")
    wait(lambda: data["text"].startswith("STOPPED\n"), "STOPPED", 20)
    capture("stop-confirmed.png")
    mark("T12", "cancellation and stationary confirmed")
    reset_scene()
    capture("reset-ready.png")
    select("Cylinder")
    mark("T13", "reset after stop, switched to Cylinder")

    clients = [node.create_client(Trigger, "/roarm_task/select_" + target)
               for target in ("sphere", "cylinder") * 5]
    assert all(cli.wait_for_service(timeout_sec=3) for cli in clients)
    requests = [cli.call_async(Trigger.Request()) for cli in clients]
    for future in requests:
        rclpy.spin_until_future_complete(node, future, timeout_sec=5)
    answers = [(future.result().success, future.result().message) for future in requests]
    print("T14 replies", answers, flush=True)
    assert sum(success for success, _ in answers) == 1, answers
    target = "Sphere" if next(i for i, (ok, _) in enumerate(answers) if ok) % 2 == 0 else "Cylinder"
    wait(lambda: data["text"].startswith("READY\n") and f"Target Object: {target}\n" in data["text"],
         "rapid requests final target")
    press("start", False)
    mark("T14", "one accepted; final verified " + target)
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
