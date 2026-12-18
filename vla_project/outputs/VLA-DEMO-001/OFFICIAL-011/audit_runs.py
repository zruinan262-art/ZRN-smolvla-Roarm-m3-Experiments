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


RED = "red_cylinder"
BLUE = "blue_sphere"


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
    if re.match(r"PASS T0[1-6][ab]? \{", line):
        _, case, metadata = line.split(" ", 2)
        info = json.loads(metadata)
        marks[info["task"]] = (case, info)
results = []
for task in sorted(run.glob("task-*"), key=lambda path: int(path.name.split("-")[1])):
    runtime = task/"runtime-fk.json"
    if not runtime.is_file():
        continue
    case, metadata = marks.get(task.name, ("UNMARKED", {}))
    context = (task/"target.txt").read_text().splitlines()
    target, scene_id, version, drop = context[0].split()
    if case != "UNMARKED":
        assert metadata["target"] == target and metadata["scene_version"] == int(version.split("=")[1])
        assert metadata["text"] in context[1]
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
    row = dict(case=case, command=metadata.get("text"), collision_max_ms=gaps[0], fcl_max_ms=gaps[1], task=task.name, target=target, scene=scene_id, version=version, nominal_drop=drop,
               selected=chosen, planned=planned, approved=approved, rejected=rejected, untested=untested, samples=int(m[1]), distance_samples=int(m[2]), closest=m[4],
               net_mm=float(m[3])*1000, lift_mm=data["lift"]["delta"][2]*1000,
               retreat_mm=data["retreat"]["delta"][2]*1000,
               xy_error_mm=math.hypot(*data["placement_error"][:2])*1000,
               target_start=position(before[target]), target_end=position(after[target]),
               non_target=position(before[other]), other_feedback_samples=len(poses),
               home_ok=True, mtc=4, moveit=1, arm=8, gripper=3)
    print(json.dumps(row))
    results.append(row)

patterns = [(r["scene"], r["target"]) for r in results]
if mode in ("matrix", "runs"):
    assert [r["case"] for r in results] == ["T01", "T02", "T03", "T04", "T05a", "T05b", "T06a", "T06b"]
    assert patterns == [("scene=01", RED), ("scene=01", BLUE), ("scene=02", RED), ("scene=02", BLUE),
                        ("scene=01", RED), ("scene=01", BLUE), ("scene=01", BLUE), ("scene=01", RED)]
    for row in results:
        second = row["scene"] == "scene=02"
        sphere = row["target"] == BLUE
        assert row["target_start"] == (.3, .05 if sphere == second else -.05, .16 if sphere else .175)
    for left, right in ((4, 5), (6, 7)):
        assert results[left]["target_end"] == results[right]["non_target"]
        assert results[left]["nominal_drop"] == "drop_y=0.2" and results[right]["nominal_drop"] == "drop_y=-0.2"
        assert int(results[right]["version"].split("=")[1]) == int(results[left]["version"].split("=")[1])+1
        gap = math.dist(results[right]["target_end"][:2], results[right]["non_target"][:2])
        assert gap >= .022
        print(json.dumps(dict(continuation=results[left]["case"][:3], object_gap_xy_m=gap,
                              unchanged_object=results[right]["non_target"])))

if mode in ("matrix", "safety"):
    probes = list(run.glob("collision-probe-*/review.txt"))
    assert len(probes)==1 and "unallowed collision" in probes[0].read_text()
    probe_other = RED if "Selected Target: Blue Sphere" in next(
        line for line in log if "collision fixture rejected SAFE" in line) else BLUE
    assert re.search(rf"^CONTACT .*\b{probe_other}\b", probes[0].read_text(), re.M), probes[0]
    assert not list(probes[0].parent.glob("action.log"))
    stop = next(p.parent for p in run.glob("task-*/stop-sample-a.cdr"))
    assert "status=5 MoveIt=-7 cancel_sent=1 cancel_accepted=1" in (stop/"action.log").read_text()
    first, second = [scene(stop/f"stop-sample-{end}.cdr").robot_state.joint_state for end in ("a","b")]
    delta = max(abs(x-y) for x,y in zip(first.position, second.position))
    assert first.name==second.name and delta<=.0001
    for p in sorted(run.glob("*/after.cdr")):
        check_world(scene(p), check_colors=True)
    print(json.dumps(dict(stop_task=stop.name, stop_joint_delta_rad=delta,
                          collision_probe=str(probes[0].relative_to(run)))))
