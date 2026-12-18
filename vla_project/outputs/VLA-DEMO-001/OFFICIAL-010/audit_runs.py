"""Verify multi-object geometry, runtime feedback and scenario gates offline."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

from moveit_msgs.msg import PlanningScene
from rclpy.serialization import deserialize_message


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


run = Path(sys.argv[1])
log = (run/"development.log").read_text().splitlines()
initial = scene(run/"initial.cdr")
check_world(initial, check_colors=True)
results = []
for task in sorted(run.glob("task-*"), key=lambda path: int(path.name.split("-")[1])):
    runtime = task/"runtime-fk.json"
    if not runtime.is_file():
        continue
    target, scene_id, version, drop = (task/"target.txt").read_text().split()
    other = BLUE if target == RED else RED
    data = json.loads(runtime.read_text())
    before = check_world(scene(task/"plan-start.cdr"), check_colors="--legacy-color" not in sys.argv)
    after = check_world(scene(task/"execution-end.cdr"))
    assert normalized(before[other]) == normalized(after[other]), task
    assert normalized(before["table"]) == normalized(after["table"]), task
    safe = next(line for line in log if "Safety: authorized" in line and "Selected Solution: " in line and str(task.resolve()) in line)
    chosen = int(re.search(r"Selected Solution: (\d+)", safe)[1])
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
    row = dict(task=task.name, target=target, scene=scene_id, version=version, nominal_drop=drop,
               selected=chosen, samples=int(m[1]), distance_samples=int(m[2]), closest=m[4],
               net_mm=float(m[3])*1000, lift_mm=data["lift"]["delta"][2]*1000,
               retreat_mm=data["retreat"]["delta"][2]*1000,
               xy_error_mm=math.hypot(*data["placement_error"][:2])*1000,
               target_start=position(before[target]), target_end=position(after[target]),
               non_target=position(before[other]), other_feedback_samples=len(poses),
               home_ok=True, mtc=4, moveit=1, arm=8, gripper=3)
    print(json.dumps(row))
    results.append(row)

patterns = [(r["scene"],r["target"]) for r in results]
single = [("scene=01",RED),("scene=01",BLUE),("scene=02",RED),("scene=02",BLUE)]
continuation = [("scene=01",RED),("scene=01",BLUE),("scene=01",BLUE),("scene=01",RED)]
checks = {line.split()[1] for line in log if line.startswith("PASS ")}
if "--single" in sys.argv:
    assert patterns[:4] == single and {f"T{i:02d}" for i in range(1,5)} <= checks
if any(flag in sys.argv for flag in ("--complete", "--continuation", "--dual")):
    start = 4 if "--complete" in sys.argv else 0
    assert patterns == (single if start else []) + continuation, patterns
    for left,right in ((start,start+1),(start+2,start+3)):
        assert results[left]["target_end"] == results[right]["non_target"]
        assert results[left]["nominal_drop"] == "drop_y=0.2" and results[right]["nominal_drop"] != "drop_y=0.2"
        assert math.dist(results[right]["target_end"][:2],results[right]["non_target"][:2]) >= .022
    end = 7 if "--dual" in sys.argv else 12
    assert checks == {f"T{i:02d}" for i in range(1 if start else 5,end)}
if any(flag in sys.argv for flag in ("--complete", "--continuation", "--safety")):
    if "--safety" in sys.argv:
        assert not results and checks == {f"T{i:02d}" for i in range(7,12)}
    probes = list(run.glob("collision-probe-*/review.txt"))
    assert len(probes)==1 and "unallowed collision" in probes[0].read_text()
    assert re.search(r"^CONTACT .*\bblue_sphere\b", probes[0].read_text(), re.M), probes[0]
    assert not list(probes[0].parent.glob("action.log"))
    stop = next(p.parent for p in run.glob("task-*/stop-sample-a.cdr"))
    assert "status=5 MoveIt=-7 cancel_sent=1 cancel_accepted=1" in (stop/"action.log").read_text()
    first, second = [scene(stop/f"stop-sample-{end}.cdr").robot_state.joint_state for end in ("a","b")]
    delta = max(abs(x-y) for x,y in zip(first.position,second.position))
    assert first.name==second.name and delta<=.0001
    for p in sorted(run.glob("*/after.cdr")):
        check_world(scene(p), check_colors=True)
    final = max(run.glob("select-*/after.cdr"), key=lambda p:int(p.parent.name.split("-")[1]))
    world = check_world(scene(final), check_colors=True)
    assert position(world[RED]) == (.3,.05,.175) and position(world[BLUE]) == (.3,-.05,.16)
    print(json.dumps(dict(test="T12", final=str(final), unique_ids=list(world), attached=[],
                          stop_joint_delta_rad=delta)))
