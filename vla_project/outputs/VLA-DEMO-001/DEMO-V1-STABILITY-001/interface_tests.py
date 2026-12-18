"""Local Mock-only interface tests. Does not launch nodes or send controller goals."""
import os
import base64
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.convert import message_to_ordereddict
from roarm_vision_interfaces.msg import LocalizationFrame
import json
import re
import subprocess
import shutil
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
    for attempt in range(1 if mode == "stress" else 2):
        previous = int(field("Scene Version"))
        press("reset")
        try:
            wait(lambda: data["text"].startswith("READY\nScene reset.")
                 and int(field("Scene Version")) > previous, "reset READY")
            return
        except RuntimeError:
            if mode == "stress" or attempt or not data["text"].startswith("ERROR\n"):
                raise
            print("Reset failed; explicit retry with original fault evidence", flush=True)



# 保留从 Action 状态流收到的所有 UUID，包含已终止的短时目标。
goals = set()
streams = {}
attachments = set()
active_attachments = []
for route in ("hand", "gripper", "execute_task_solution"):
    def record(msg, channel=route):
        streams[channel] = True
        goals.update((channel, bytes(item.goal_info.goal_id.uuid).hex())
                     for item in msg.status_list)

    node.create_subscription(GoalStatusArray, f"/_roarm_control/{route}/_action/status",
                             record, QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))


def record_scene(msg):
    attachments.update(x.object.id for x in msg.robot_state.attached_collision_objects)
    if not msg.is_diff:
        active_attachments[:] = [(item.object.id, item.link_name)
                                 for item in msg.robot_state.attached_collision_objects]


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


RED, BLUE = "vision_01", "vision_02"
RED_TEXT, BLUE_TEXT = "抓取红色圆柱体", "抓取蓝色球体"
evidence = Path(os.environ["ROARM_UI_EVIDENCE"])

def fixture(name, status="VISION_VALID"):
    response = call(Trigger, "/roarm_vision/test/"+name, Trigger.Request())
    assert response.success, response.message
    spin_for(.75)
    wait(lambda: field("Vision Status") == status, "vision fixture " + name, 15.)


def save_images(task):
    source = deserialize_message((task/"vision-prepare.cdr").read_bytes(), LocalizationFrame)
    stamp = source.source_header.stamp
    key = stamp.sec*10**9+stamp.nanosec
    def matching_media(channel):
        path = evidence/"vision-media"/(channel+".jsonl")
        if not path.exists():
            return None
        for line in reversed(path.read_text().splitlines()):
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row["stamp_ns"] == key:
                return row
        return None
    wait(lambda: matching_media("camera") and matching_media("detector"), "exact source evidence", 3.)
    for name, channel in (("raw","camera"),("annotated","detector")):
        row = matching_media(channel)
        shutil.copyfile(evidence/"vision-media"/row["png"], task/(name+".png"))
    (task/"vision.json").write_text(json.dumps(message_to_ordereddict(source), indent=2))
    (task/"detections.json").write_text(json.dumps(matching_media("detector")["detections"], indent=2))


def reviewed(raw, target, duplicate=False):
    for attempt in range(1 if mode == "stress" else 3):
        _, auth = context()
        previous_goals = goals.copy()
        previous_attachments = attachments.copy()
        command("prepare", raw)
        if duplicate:
            assert command("prepare", raw, False).startswith("BUSY_")
            duplicate = False
        wait(lambda: context()[1] > auth and data["text"].startswith("PLANNING\n"),
             "vision planning", 30.)
        # 文件在进入 MTC 之前生成，趁图像仍在缓存时同步归档。
        def task_dir():
            value = data["text"].split("Evidence Directory:\n",1)[1].splitlines()[0]
            path = Path(value)
            return path if path.name.startswith("task-") and (path/"vision-prepare.cdr").is_file() else None
        wait(task_dir,"vision snapshot",20.)
        task = task_dir()
        save_images(task)
        wait(lambda: data["text"].startswith("SAFE\n") or
             data["text"].startswith("READY\nNo candidate passed safety"),
             "prepare verdict", 180.)
        assert goals == previous_goals and attachments == previous_attachments
        if data["text"].startswith("SAFE\n"):
            assert field("Matched Object") == target, data["text"]
            return task, context()
        press("start", False)
        print("REPLAN unchanged requested position", attempt+1,flush=True)
    raise RuntimeError("No candidate passed all filters; motion withheld")


def complete(case, raw, target):
    planning_start = time.monotonic()
    task, (version,auth) = reviewed(raw,target)
    planning_s = time.monotonic() - planning_start
    if case in ("F01","F07"):
        capture(case+"-safe.png")
    execution_start = time.monotonic()
    command("start",raw,version=version,authorization=auth)
    wait(lambda: data["text"].startswith(("EXECUTING\n","READY\n","COMPLETED\n")),
         "explicit Start verdict",30.)
    wait(lambda: data["text"].startswith(("READY\n","COMPLETED\n","STOPPED\n")),
         "execution terminal",150.)
    assert data["text"].startswith("COMPLETED\n"), data["text"]
    assert (task/"runtime-fk.json").is_file()
    process_names = {"move_group", "rviz2", "ros2_control_no", "task_manager", "truth_auditor"}
    resources = subprocess.check_output(["ps", "-eo", "pid,comm,pcpu,rss"], text=True)
    (task/"test-timing.json").write_text(json.dumps({
        "prepare_to_safe_s": planning_s, "start_to_completed_s": time.monotonic()-execution_start,
        "cpu_lifetime_percent_rss_kib": [line.split() for line in resources.splitlines()
                                        if len(line.split()) == 4 and line.split()[1] in process_names]
    }, indent=2)+"\n")
    if case in ("F01","F02","F05b","F06b","F07","F08"):
        capture(case+"-completed.png")
    mark(case,json.dumps({"task":task.name,"target":target,"raw":raw,
                          "version":version},ensure_ascii=False))
    if mode == "stress":
        subprocess.run([sys.executable, str(Path(__file__).with_name("audit_runs.py")),
                        str(evidence), "partial"], check=True)


def reject(case, raw, status):
    baseline = motion_baseline()
    _, auth = context()
    command("prepare",raw)
    wait_command(raw,status,auth)
    press("start",False)
    no_motion(case,baseline)
    mark(case,status)


def stale_start(case, scenario, status):
    raw = RED_TEXT
    _, (version,auth) = reviewed(raw,RED,duplicate=case=="S08")
    if case == "S18":
        before = motion_baseline()
        press("collision_probe")
        wait(lambda: data["text"].startswith("SAFE\n") and
             "collision fixture rejected" in data["text"], "non-target overlap fixture",30.)
        no_motion("S18-FCL",before)
        mark("S18-FCL","offline non-target overlap rejected")
    fixture(scenario)
    baseline = motion_baseline()
    command("start",raw,version=version,authorization=auth)
    wait(lambda: data["text"].startswith("READY\n"+status),status,60)
    assert command("start",raw,False,version=version,authorization=auth) == "STALE_COMMAND_OR_AUTHORIZATION"
    no_motion(case,baseline)
    mark(case,status)
    fixture("normal")


def safety():
    for case,scenario,observed in (("S01","off","STALE_VISION"),("S02","stale","STALE_VISION"),
                                   ("S03","no_info","STALE_VISION"),("S04","no_tf","INVALID_LOCALIZATION"),
                                   ("S05","unknown","UNKNOWN_TARGET"),("S06","ambiguous","VISION_VALID"),
                                   ("S17","missing","VISION_VALID")):
        fixture(scenario,observed)
        reject(case,"抓取红色物体",{"S06":"AMBIGUOUS_TARGET","S17":"INCOMPLETE_VISION"}.get(case,observed))
        if case in ("S05","S06"):
            capture(case+"-vision-rejected.png")
    fixture("normal")
    reject("S07","抓取红色球体","TARGET_NOT_FOUND")
    baseline = motion_baseline()
    press("start",False)
    no_motion("S12",baseline)
    mark("S12","No safety authorization")

    stale_start("S08","shift_target","TARGET_CHANGED")
    stale_start("S09","shift_other","NON_TARGET_CHANGED")
    stale_start("S18","hidden_shift","TRUTH_WORLD_CHANGED")

    _, (version,auth) = reviewed(RED_TEXT,RED)
    baseline = motion_baseline()
    command("edit",BLUE_TEXT)
    wait_command(BLUE_TEXT,"UNPARSED",auth)
    command("start",RED_TEXT,False,version=version,authorization=auth)
    no_motion("S10",baseline)
    mark("S10","Edited command invalidated previous authorization")

    _, (version,auth) = reviewed(RED_TEXT,RED)
    command("start",RED_TEXT,version=version,authorization=auth)
    wait(lambda: data["text"].startswith("EXECUTING\n") and
         field("Current Stage") == "move to pick","Mock active",30.)
    command("start",RED_TEXT,False,version=version,authorization=auth)
    mark("S13","duplicate Prepare and Start rejected")
    command("edit",BLUE_TEXT,False)
    press("scene_02",False)
    press("select_sphere",False)
    mark("S11","execution mutation rejected")
    press("stop")
    state("STOPPED")
    capture("S14-stopped.png")
    mark("S14","MTC canceled with stationary feedback")
    reset_scene()
    capture("S15-reset.png")
    mark("S15","reset and visual world rebuild")

    def topics(actor):
        return {name for name,_ in node.get_subscriber_names_and_types_by_node(actor,"/")}
    assert "/roarm_evaluation/mock_truth" not in topics("roarm_task_manager")
    assert "/roarm_evaluation/mock_truth" in topics("independent_truth_auditor")
    assert "/get_planning_scene" not in topics("plane_localizer")
    assert "/roarm_vision/localizations" in topics("roarm_task_manager")
    mark("S16",{"manager_subscriptions":sorted(topics("roarm_task_manager")),
                "audit_subscriptions":sorted(topics("independent_truth_auditor"))})


try:
    wait(lambda: bool(data["text"]),"initial",35)
    state("READY")
    spin_for(1.)
    if mode == "cold":
        wait(lambda: field("Vision Status") == "VISION_VALID", "cold ready with fresh vision", 15.)
        baseline = motion_baseline()
        no_motion("cold ready", baseline)
        mark("COLD_READY", "fresh vision, no new goals")
    if mode in ("display","resume","tail"):
        baseline = motion_baseline()
        _, auth = context()
        command("detect", "")
        wait_command("", "VISION_VALID", auth)
        capture("unified-vision.png")
        no_motion("Detect & Localize", baseline)
        mark("UI", "Detect & Localize, no motion; screenshot retained")
        if mode == "display":
            prepared, _ = reviewed(RED_TEXT, RED)
            baseline = motion_baseline()
            press("collision_probe")
            wait(lambda: data["text"].startswith("SAFE\n") and
                 "collision fixture rejected" in data["text"], "independent collision fixture",30.)
            no_motion("S18-FCL",baseline)
            capture("unified-safe.png")
            mark("S18-FCL",str(prepared))
    if mode == "pair":
        complete("F01", RED_TEXT, RED)
        reset_scene()
        complete("F02", BLUE_TEXT, BLUE)
        reset_scene()
    if mode == "stress":
        localizer_topics = {name for name, _ in
                            node.get_subscriber_names_and_types_by_node("plane_localizer", "/")}
        assert "/roarm_vision/camera/transform" in localizer_topics
        assert not any(name.startswith("/roarm_evaluation/") for name in localizer_topics)
        mark("STRESS_LOCALIZER_INPUTS", sorted(localizer_topics))
        config = json.loads(Path(__file__).with_name("stress-cases.json").read_text())
        for row in config["cases"]:
            case, number = row["case"], row["scene"]
            print("ATTEMPT", case, flush=True)
            if case not in ("T01", "T20"):
                reset_scene()
            if case == "T11":
                scene(number)
            complete(case, row["command"], row["target"])
    if mode in ("smoke","runs","matrix"):
        complete("F01",RED_TEXT,RED)
    if mode in ("runs","matrix"):
        reset_scene()
        complete("F02",BLUE_TEXT,BLUE)
        reset_scene()
    if mode in ("swap","runs","matrix"):
        scene("02")
        complete("F03","Pick the red cylinder",RED)
        reset_scene()
        complete("F04","Pick the blue sphere",BLUE)
        reset_scene()
        scene("01")
    if mode == "pilot":
        complete("F05a","抓取红色物体",RED)
        complete("F05b","抓取球体",BLUE)
        reset_scene()
    if mode in ("continuation","runs","matrix","resume"):
        complete("F05a","抓取红色物体",RED)
        complete("F05b","抓取球体",BLUE)
        reset_scene()
        complete("F06a","Pick the sphere",BLUE)
        complete("F06b","Pick the cylinder",RED)
        reset_scene()
    if mode in ("newpos","runs","matrix","resume","tail","pilot"):
        fixture("f07")
        reset_scene()
        complete("F07",RED_TEXT,RED)
        fixture("f08")
        reset_scene()
        complete("F08",BLUE_TEXT,BLUE)
        fixture("normal")
        reset_scene()
    if mode in ("safety","matrix","resume","tail"):
        safety()
        if mode == "safety":
            fixture("normal")
            reset_scene()
            _, (version, auth) = reviewed(RED_TEXT, RED)
            reset_scene()
            baseline = motion_baseline()
            command("start", RED_TEXT, False, version=version, authorization=auth)
            no_motion("reset SAFE invalidated authorization", baseline)
            mark("RESET_SAFE", "fresh scene and old Start rejected")
            fixture("off", "STALE_VISION")
            press("reset")
            wait(lambda: data["text"].startswith("ERROR\nNO_FRESH_VISION_AFTER_RESET"), "ERROR", 35.)
            before = motion_baseline()
            press("start", False)
            no_motion("Reset failed with stale vision", before)
            response = call(Trigger, "/roarm_vision/test/normal", Trigger.Request())
            assert response.success, response.message
            wait(lambda: field("Vision Status") == "VISION_VALID", "ERROR", 15.)
            reset_scene()
            mark("RESET_ERROR", "Start refused after failed visual rebuild; fresh Reset returned READY")
    if mode == "attached-reset":
        fixture("no_tf", "INVALID_LOCALIZATION")
        reject("S04", RED_TEXT, "INVALID_LOCALIZATION")
        fixture("normal")
    if mode in ("safety", "attached-reset"):
        _, (version, auth) = reviewed(RED_TEXT, RED)
        command("start", RED_TEXT, version=version, authorization=auth)
        wait(lambda: data["text"].startswith("EXECUTING\n") and
             active_attachments == [(RED, "hand_tcp")] and field("Current Stage") in
             ("lift object", "move to place"), "confirmed active attachment", 35.)
        press("stop")
        state("STOPPED")
        assert [(item.object.id, item.link_name) for item in snapshot()[1]] == [(RED, "hand_tcp")]
        if mode == "attached-reset":
            previous = int(field("Scene Version"))
            press("reset")
            wait(lambda: data["text"].startswith("READY\nScene reset.") and
                 int(field("Scene Version")) > previous, "attached Reset without command retry", 45.)
        else:
            reset_scene()
        assert not snapshot()[1]
        capture("reset-from-attachment.png")
        mark("RESET_ATTACHED", "stopped with target attached, checked Reset returned home")
    print("MATRIX_COMPLETE",mode,flush=True)
finally:
    node.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
