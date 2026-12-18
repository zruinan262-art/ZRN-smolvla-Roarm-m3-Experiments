"""使用面板相同的 ROS 服务验收 Mock 场景，保存真实终态和 Action 授权证据。"""
import json
import os
import subprocess

import psutil
from pathlib import Path
import re
import sys
import time

import rclpy
from action_msgs.msg import GoalStatusArray
from rclpy.qos import DurabilityPolicy, QoSProfile
from roarm_task_control.srv import TaskCommand
from std_msgs.msg import String
from std_srvs.srv import Trigger


def run(mode):
    root = Path(os.environ["ROARM_UI_EVIDENCE"])
    node = rclpy.create_node("extension_verification")
    data = {"state": ""}
    samples = (root/"resource-samples.jsonl").open("w")
    parent = psutil.Process(os.getppid())
    started = time.monotonic()
    next_sample = started
    photographed = set()

    def measure():
        nonlocal next_sample
        now = time.monotonic()
        if now < next_sample:
            return
        next_sample = now + 1.
        processes = []
        for process in parent.children(recursive=True):
            try:
                with process.oneshot():
                    cpu = process.cpu_times()
                    processes.append({"pid": process.pid, "name": process.name(),
                                      "cpu_seconds": cpu.user+cpu.system, "rss": process.memory_info().rss})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        print(json.dumps({"elapsed_s": now-started, "processes": processes}), file=samples, flush=True)

    def screenshot(label):
        helper = os.getenv("ROARM_OPT_SCREENSHOT")
        if not helper or label in photographed:
            return
        try:
            tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True, timeout=2)
            window = next(line.split()[0] for line in tree.splitlines()
                          if str(root/"stability001.rviz") in line and "RViz" in line)
            info = subprocess.check_output(["xwininfo", "-id", window], text=True, timeout=2)
            width, height = [re.search(name + r":\s+(\d+)", info).group(1) for name in ("Width", "Height")]
            subprocess.run([sys.executable, helper, window, str(root/(label+".png")), width, height],
                           timeout=3, check=True)
            photographed.add(label)
        except (OSError, StopIteration, AttributeError, subprocess.SubprocessError) as error:
            print("Screenshot unavailable", error, flush=True)
    goals = set()
    qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(String, "/roarm_task/state", lambda msg: data.update(state=msg.data), qos)
    node.create_subscription(GoalStatusArray, "/_roarm_control/execute_task_solution/_action/status",
                             lambda msg: goals.update(bytes(x.goal_info.goal_id.uuid) for x in msg.status_list), qos)

    def field(key):
        return re.search(rf"^{key}: ([^\n]*)", data["state"], re.M).group(1)

    def wait(predicate, label, seconds=200):
        end = time.monotonic()+seconds
        while time.monotonic() < end:
            rclpy.spin_once(node, timeout_sec=.1)
            current = data["state"]
            measure()
            if current.startswith("EXECUTING\n") and "Current Stage: lift object" in current:
                screenshot("attached-lift")
            if predicate(current):
                print(label, current.replace("\n", " | "), flush=True)
                return
            if current.startswith("ERROR\n") and label not in ("reset", "switch", "refusal"):
                raise RuntimeError(current)
        raise TimeoutError(label + " " + data["state"])

    def call(kind, route, request):
        client = node.create_client(kind, "/roarm_task/"+route)
        try:
            assert client.wait_for_service(timeout_sec=5), route
            future = client.call_async(request)
            rclpy.spin_until_future_complete(node, future, timeout_sec=6)
            reply = future.result()
            assert reply is not None, route
            return reply
        finally:
            node.destroy_client(client)

    def button(route, accepted=True):
        reply = call(Trigger, route, Trigger.Request())
        print(route, reply.success, reply.message, flush=True)
        assert reply.success == accepted

    def text(op, command, accepted=True, token=None):
        req = TaskCommand.Request()
        req.operation, req.text = op, command
        req.scene_version, req.authorization = token or (int(field("Scene Version")), int(field("Authorization")))
        reply = call(TaskCommand, "task_command", req)
        print(op, command, reply.accepted, reply.status, flush=True)
        assert reply.accepted == accepted

    def switch(route, expected=None):
        ver = int(field("Scene Version"))
        count = len(goals)
        button(route)
        wait(lambda s: s.startswith("READY\nScene loaded.") and int(field("Scene Version")) > ver and
             (expected is None or expected in s), "switch", 35)
        assert len(goals) == count, "switch sent motion"

    def reset():
        ver = int(field("Scene Version"))
        button("reset")
        wait(lambda s: s.startswith("READY\nScene reset.") and int(field("Scene Version")) > ver, "reset")

    def prepare(command, refusal=False):
        count = len(goals)
        initial_auth = int(field("Authorization"))
        text("prepare", command)
        outcomes = ("ERROR\n", "READY\n", "SAFE\n") if refusal else ("SAFE\n",)
        wait(lambda s: s.startswith(("ERROR\n", "READY\n", "SAFE\n")) and
             int(field("Authorization")) > initial_auth,
             "refusal" if refusal else "prepared")
        if not refusal:
            assert data["state"].startswith(outcomes), data["state"]
        assert len(goals) == count, "Prepare sent motion"
        if data["state"].startswith("SAFE\n"):
            screenshot("approved")
        return int(field("Scene Version")), int(field("Authorization"))

    def finish(command, sorting=False):
        text("start", command)
        wait(lambda s: s.startswith("COMPLETED\n") and
             (not sorting or "Completed 4 / Remaining 0 / Failed 0" in s), "complete", 450)

    red, blue = "Pick and place the red cylinder.", "把蓝色球体放到目标区域。"
    sort = "Sort all objects by color."
    try:
        wait(lambda s: s.startswith("READY\n"), "initial", 50)
        if mode == "visual":
            sys.path.insert(0, str(Path(__file__).parent/"vision"))
            from verify_scene import SceneVerifier
            visual = SceneVerifier(node, root)
            def capture(label, obstacle=False):
                visual.verify(label, obstacle, int(field("Image Epoch")))
                for _ in range(3):
                    screenshot(label)
                    if label in photographed or not os.getenv("ROARM_OPT_SCREENSHOT"):
                        break
                    time.sleep(.5)
            capture("exp-001-scene-01")
            switch("scene_02", "Scene 02")
            capture("exp-001-scene-02")
            switch("exp_2", "Experiment: 2")
            capture("exp-002-scene-01")
            switch("scene_02","Scene 02")
            capture("exp-002-scene-02")
            switch("exp_3","Scene A")
            capture("exp-003-scene-a")
            switch("scene_02","Scene B")
            capture("exp-003-scene-b", True)
            switch("scene_03","Scene C")
            capture("exp-003-scene-c", True)
            assert not goals
        if mode == "integration":
            token = prepare(red)
            switch("exp_2", "Experiment: 2")
            text("start", red, False, token)
            switch("exp_3", "Scene A")
            switch("exp_1", "Experiment: 1")
        if mode in ("one", "all"):
            prepare(red)
            finish(red)
            switch("scene_02", "Scene 02")
            prepare(blue)
            finish(blue)
        if mode in ("sort", "all", "sort-stop", "layout1", "layout2"):
            switch("exp_2", "Experiment: 2")
            if mode == "layout2":
                switch("scene_02", "Scene 02")
                sort = "按颜色分类所有物体。"
            prepare(sort)
            if mode == "sort-stop":
                text("start", sort)
                wait(lambda s: s.startswith("EXECUTING\n") and "Current Stage: move to pick" in s, "moving")
                button("exp_3", False)
                button("stop")
                wait(lambda s: s.startswith("STOPPED\n"), "stopped")
                text("start", sort, False)
                reset()
            else:
                finish(sort, True)
                if mode in ("sort", "all"):
                    switch("scene_02", "Scene 02")
                    chinese = "按颜色分类所有物体。"
                    prepare(chinese)
                    finish(chinese, True)
                reset()
        if mode in ("obstacle", "all", "obstacle-b", "obstacle-c"):
            if mode in ("obstacle", "all"):
                if mode == "all":
                    switch("exp_1", "Experiment: 1")
                old_token = prepare(red) if mode == "all" else None
            else:
                old_token = None
            switch("exp_3", "Scene A")
            if old_token:
                text("start", red, False, old_token)
            if mode in ("obstacle", "all"):
                prepare(red)
                finish(red)
            if mode != "obstacle-c":
                switch("scene_02", "Scene B")
                prepare(red)
                finish(red)
            if mode != "obstacle-b":
                switch("scene_03", "Scene C")
                token = prepare(red, True)
                assert not data["state"].startswith("SAFE\n"), "Blocked scene was authorized"
                text("start", red, False, token)
                reset()
                switch("exp_1", "Experiment: 1")
        print("PASS", mode, "MTC goals observed", len(goals), flush=True)
    finally:
        (root/"final-state.txt").write_text(data["state"])
        samples.close()
        node.destroy_node()


if __name__ == "__main__":
    rclpy.init(args=[])
    status = 1
    root = Path(os.environ["ROARM_UI_EVIDENCE"])
    try:
        run(sys.argv[1])
        status = 0
    finally:
        (root/"development-exit").write_text(f"{status}\n")
        rclpy.shutdown()
