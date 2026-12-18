"""Verify multi-object geometry, runtime feedback and scenario gates offline."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

from moveit_msgs.msg import PlanningScene
from rclpy.serialization import deserialize_message
from moveit_task_constructor_msgs.msg import Solution


RED = "vision_01"
BLUE = "vision_02"


def scene(path):
    return deserialize_message(path.read_bytes(), PlanningScene)


def position(obj):
    p = obj.pose.position
    return (p.x, p.y, p.z)


def check_world(view, check_colors=False):
    result = {o.id: o for o in view.world.collision_objects}
    assert len(result) == len(view.world.collision_objects) == 3
    assert set(result) == {RED, BLUE, "table"}
    assert not view.robot_state.attached_collision_objects
    for name, (kind, dims) in {RED: (3, [.05, .01]), BLUE: (2, [.01]), "table": (1, [.4,.5,.1])}.items():
        geom = result[name].primitives
        assert len(geom) == 1 and geom[0].type == kind and list(geom[0].dimensions) == dims
    if check_colors:
        colors = {item.id: (item.color.r, item.color.g, item.color.b, item.color.a)
                  for item in view.object_colors}
        assert colors[RED] == (1.,0.,0.,1.) and colors[BLUE] == (0.,0.,1.,1.), colors
    return result


def normalized(item):
    item.header.stamp.sec = 0
    item.header.stamp.nanosec = 0
    return item


def sample_gaps(path):
    # 从实际所选候选的关节轨迹时间戳重放筛选器时间格。
    message = deserialize_message(path.read_bytes(), Solution)
    collision_max, distance_max = 0, 0
    for part in message.sub_trajectory:
        segment_start = 0
        for point in part.trajectory.joint_trajectory.points:
            end = point.time_from_start.sec * 10**9 + point.time_from_start.nanosec
            span = end - segment_start
            samples = max(1, (span+1999999)//2000000)
            collision_max = max(collision_max, (span+samples-1)//samples)
            previous = segment_start
            for i in range(5, samples+5, 5):
                stamp = segment_start + span*min(i, samples)//samples
                distance_max = max(distance_max, stamp-previous)
                previous = stamp
            segment_start = end
    assert 0 < collision_max <= 2_000_000 and 0 < distance_max <= 10_000_000
    return collision_max / 1e6, distance_max / 1e6


run = Path(sys.argv[1]).resolve()
mode = sys.argv[2]

log = (run/"development.log").read_text().splitlines()
initial = scene(run/"initial.cdr")
check_world(initial, check_colors=True)
marks = {}
for line in log:
    if re.match(r"PASS (?:F0[1-8][ab]?|T(?:0[1-9]|1[0-9]|20)) \{", line):
        _, case, metadata = line.split(" ", 2)
        info = json.loads(metadata)
        marks[info["task"]] = (case, info)
results = []
for task in sorted(run.glob("task-*"), key=lambda path: int(path.name.split("-")[1])):
    runtime = task/"runtime-fk.json"
    if not runtime.is_file() or task.name not in marks:
        continue
    case, metadata = marks.get(task.name, ("UNMARKED", {}))
    context = (task/"target.txt").read_text().splitlines()
    target, scene_id, version, drop = context[0].split()
    if case != "UNMARKED":
        assert metadata["target"] == target and metadata["version"] == int(version.split("=")[1])
        assert metadata["raw"] in "\n".join(context[1:])
    other = BLUE if target == RED else RED
    data = json.loads(runtime.read_text())
    before = check_world(scene(task/"plan-start.cdr"), check_colors=True)
    after = check_world(scene(task/"execution-end.cdr"))
    assert normalized(before[other]) == normalized(after[other]), task
    assert normalized(before["table"]) == normalized(after["table"]), task
    safe = next(line for line in log if "Safety Status: authorized" in line and "Selected Solution: " in line and str(task.resolve()) in line)
    chosen = int(re.search(r"Selected Solution: (\d+)", safe)[1])
    planned = int(re.search(r"Planning Solutions: (\d+)", safe)[1])
    screened = re.search(r"Safety Result: (\d+) passed / (\d+) rejected / (\d+) untested", safe)
    approved, rejected, untested = map(int, screened.groups())
    assert planned == approved + rejected + untested and approved >= 1
    review = (task/f"candidate_{chosen}.txt").read_text()
    m = re.search(r"REVIEW PASS samples=(\d+) distance_samples=(\d+) min_m=(\S+) pair=(\S+)",review)
    assert m and float(m[3]) >= .002 and f" {other} " in review
    poses = [p for _,p in data["non_target_feedback"]]
    assert poses and all(p == poses[0] for p in poses)
    assert all(abs(a-b) < 1e-8 for a,b in zip(position(before[other]), [row[3] for row in poses[0]][:3]))
    assert data["target_id"] == target and data["home_ok"] and data["gripper_successes"] == 3 and data["hand_successes"] == 8
    assert data["mtc"][2:] == [4, {"error_code":{"val":1}}]
    counts = Counter()
    for raw in (task/"observe.jsonl").read_text().splitlines():
        # 记录器和 stderr 共享日志，关停回溯保留在原文件。
        if not re.match(r"^\[\d", raw):
            continue
        _, key, value = json.loads(raw)
        if key == "/monitored_planning_scene" and not value[0]:
            attached = [(item["object"]["id"], item["link_name"]) for item in value[2]]
            assert attached in ([], [(target, "hand_tcp")]), (task, attached)
            names = [item["id"] for item in value[1]]
            assert len(names) == len(set(names))
            assert set(names) == ({other, "table"} if attached else {target, other, "table"}), (task, names)
        if key == "action_result":
            assert value[2] == 4, value
            counts[value[0]] += 1
    assert sorted(counts.values()) == [1,3,8], counts
    for metric in ("lift","retreat"):
        dx,dy,dz = data[metric]["delta"]
        assert abs(dz-.03) <= .001 and math.hypot(dx,dy) <= .001
    gaps = sample_gaps(task/"selected.cdr")
    action = (task/"action.log").read_text()
    assert "status=4 MoveIt=1" in action, action
    independent = (task/f"candidate_{chosen}-truth.txt").read_text()
    truth_review = re.search(r"REVIEW PASS samples=\d+ distance_samples=\d+ min_m=(\S+)", independent)
    assert truth_review and float(truth_review[1]) >= .002
    assert "TRUTH_RECHECK 1" in (task/f"candidate_{chosen}-recheck.txt").read_text()
    assert "NON_TARGET_ENVELOPE_M 0.005" in review
    truths = {}
    for truth_row in independent.splitlines():
        match = re.fullmatch(r"(vision_0[12]) truth=([^ ]+ [^ ]+ [^ ]+) perceived=([^ ]+ [^ ]+ [^ ]+) xy_error_mm=(\S+)", truth_row)
        if match:
            truths[match[1]] = (list(map(float,match[2].split())), float(match[4]))
    assert len(truths) == 2
    assert truths[target][1] <= (5. if case in ("F07","F08") else 3.)
    if case.startswith("T"):
        config = json.loads((run.parent/"stress-cases.json").read_text())
        expected = next(spec for spec in config["cases"] if spec["case"] == case)
        assert scene_id == "scene=" + expected["scene"]
        assert target == expected["target"] and metadata["raw"] == expected["command"]
        initial = config["initial_world_m"][expected["scene"]]
        assert math.dist(truths[target][0], initial[target]) <= .00001
        if case != "T20":
            assert math.dist(truths[other][0], initial[other]) <= .00001
    source = json.loads((task/"vision.json").read_text())
    for body in (target, other):
        estimate = next(item for item in source["estimates"]
                        if item["shape"] == ("sphere" if body == BLUE else "cylinder"))
        assert estimate["localization_status"] == "VALID"
        assert math.dist(position(before[body])[:2],
                         (estimate["estimated_x"],estimate["estimated_y"])) < 1e-6
    matched_shape = "sphere" if target == BLUE else "cylinder"
    estimated = next(x for x in source["estimates"] if x["shape"] == matched_shape)
    assert estimated["color"] == ("blue" if target == BLUE else "red")
    assert all((task/name).is_file() for name in ("raw.png","annotated.png","detections.json","vision-before-action.cdr"))
    events = [json.loads(line) for line in (run/"mock-world.jsonl").read_text().splitlines()]
    stamp = source["source_header"]["stamp"]
    prepared = stamp["sec"]*10**9+stamp["nanosec"]
    releases = [event for event in events if event["event"] == "release" and
                event["track"] == (1 if target==BLUE else 0) and
                prepared < event["stamp_ns"] <= (task/"execution-end.cdr").stat().st_mtime_ns+500_000_000]
    assert len(releases) == 1, (case,releases)
    release = releases[0]
    assert math.dist(release["fk_release"], data["placed"]) <= .001
    assert math.dist(release["objects"][0 if target==BLUE else 1]["center"], truths[other][0]) <= .00001
    row = dict(truth_net_mm=float(truth_review[1])*1000,
               vision_error_mm=truths[target][1], truth_start=truths[target][0],
               truth_other=truths[other][0], rendered_release=release["fk_release"],
               release_disagreement_mm=release["disagreement_m"]*1000, case=case, command=metadata.get("raw"), collision_max_ms=gaps[0], fcl_max_ms=gaps[1], task=task.name, target=target, scene=scene_id, version=version, nominal_drop=drop,
               selected=chosen, planned=planned, approved=approved, rejected=rejected, untested=untested, samples=int(m[1]), distance_samples=int(m[2]), closest=m[4],
               net_mm=float(m[3])*1000, lift_mm=data["lift"]["delta"][2]*1000,
               retreat_mm=data["retreat"]["delta"][2]*1000,
               xy_error_mm=math.hypot(*data["placement_error"][:2])*1000,
               rendered_xy_error_mm=math.dist(release["fk_release"][:2], data["nominal_place"][:2])*1000,
               target_start=position(before[target]), target_end=position(after[target]),
               non_target=position(before[other]), other_feedback_samples=len(poses),
               home_ok=True, mtc=4, moveit=1, arm=8, gripper=3)
    print(json.dumps(row))
    results.append(row)


expected = {
    "matrix": ["F01","F02","F03","F04","F05a","F05b","F06a","F06b","F07","F08"],
    "runs": ["F01","F02","F03","F04","F05a","F05b","F06a","F06b","F07","F08"],
    "pair": ["F01", "F02"], "pilot": ["F05a","F05b","F07","F08"], "stress": [f"T{i:02}" for i in range(1, 21)],
    "smoke": ["F01"], "swap": ["F03","F04"], "continuation":["F05a","F05b","F06a","F06b"],
    "newpos":["F07","F08"], "safety": [], "tail":["F07","F08"], "resume":["F05a","F05b","F06a","F06b","F07","F08"]
}
if mode in expected:
    assert [r["case"] for r in results] == expected[mode], results
for case in ("F05","F06"):
    pair = [row for row in results if row["case"].startswith(case)]
    if len(pair) == 2:
        assert math.dist(pair[0]["rendered_release"],pair[1]["truth_other"]) <= .00001
        assert pair[0]["nominal_drop"] == "drop_y=0.2" and pair[1]["nominal_drop"] == "drop_y=-0.2"
        print(json.dumps(dict(continuation=case, unchanged_placed_object=pair[1]["truth_other"])))
pair = [row for row in results if row["case"] in ("T19", "T20")]
if len(pair) == 2:
    assert math.dist(pair[0]["rendered_release"], pair[1]["truth_other"]) <= .00001
    assert pair[0]["nominal_drop"] == "drop_y=0.2" and pair[1]["nominal_drop"] == "drop_y=-0.2"
for case in ("F07","F08"):
    hit = next((row for row in results if row["case"]==case),None)
    if hit:
        config = json.loads((run.parent/"acceptance.json").read_text())
        assert hit["truth_start"][:2] == config[case+("_red_xy_m" if case=="F07" else "_blue_xy_m")]
if mode in ("matrix","safety","resume","tail"):
    safety = {line.split()[1] for line in log if re.match(r"PASS S\d{2} ", line)}
    assert safety == {f"S{i:02d}" for i in range(1,19)}, safety
    stops = sorted((p.parent for p in run.glob("task-*/stop-sample-a.cdr")),
                   key=lambda path: int(path.name.split("-")[1]))
    assert stops
    for stop in stops:
        assert "status=5 MoveIt=-7 cancel_sent=1 cancel_accepted=1" in (stop/"action.log").read_text()
        a,b = [scene(stop/f"stop-sample-{end}.cdr").robot_state.joint_state for end in ("a","b")]
        delta = max(abs(x-y) for x,y in zip(a.position,b.position))
        assert a.name==b.name and delta <= .0001
        print(json.dumps(dict(safety_passes=len(safety),stop_task=stop.name,stop_joint_delta_rad=delta)))

if mode == "stress":
    config = json.loads((run.parent/"stress-cases.json").read_text())
    errors = [max(row["xy_error_mm"], row["rendered_xy_error_mm"]) for row in results]
    mean, worst = sum(errors)/len(errors), max(errors)
    print(json.dumps({"stress_mean_placement_mm": mean, "stress_max_placement_mm": worst}))
    assert mean <= config["placement_mean_mm"] and worst <= config["placement_max_mm"]
