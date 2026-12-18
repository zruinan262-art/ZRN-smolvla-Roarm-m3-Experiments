"""Offline audit of one completed, ROS-isolated alternation matrix."""
from collections import Counter
from pathlib import Path
import json
import math
import re
import sys

from moveit_msgs.msg import PlanningScene
from rclpy.serialization import deserialize_message


run = Path(sys.argv[1])
log = (run / "development.log").read_text().splitlines()
events = (run / "events.log").read_text()
kinds = {"Cylinder": (3, [0.05, 0.01], 0.175), "Sphere": (2, [0.01], 0.160)}


def read_scene(path):
    return deserialize_message(path.read_bytes(), PlanningScene)


def target_scene(path, name, initial):
    scene = read_scene(path)
    assert not scene.robot_state.attached_collision_objects, path
    objects = [obj for obj in scene.world.collision_objects if obj.id == "object"]
    assert len(objects) == 1 and len(objects[0].primitives) == 1, path
    obj = objects[0]
    kind, dims, z = kinds[name]
    shape = obj.primitives[0]
    assert shape.type == kind and list(shape.dimensions) == dims, path
    xyz = [obj.pose.position.x, obj.pose.position.y, obj.pose.position.z]
    if initial:
        assert all(abs(a-b) <= 1e-6 for a,b in zip(xyz, (0.3, 0., z))), path
    else:
        assert abs(xyz[2] - z - .0001) <= .001, path
    return xyz


def task_results(task):
    target, revision = (task / "target.txt").read_text().split()
    assert revision.startswith("scene_version=")
    safe = next(line for line in log if line.startswith("SAFE SAFE") and str(task.resolve()) in line)
    selected = int(re.search(r"Selected Solution: (\d+)", safe)[1])
    review = (task / f"candidate_{selected}.txt").read_text()
    match = re.search(r"^REVIEW PASS samples=(\d+) distance_samples=(\d+) min_m=(\S+) pair=(\S+)", review, re.M)
    assert match and float(match[3]) >= 0.002, task
    fk = json.loads((task / "runtime-fk.json").read_text())
    assert fk["home_ok"], task
    for axis in ("lift", "retreat"):
        dx, dy, dz = fk[axis]["delta"]
        assert abs(dz-.030) <= .001 and math.hypot(dx,dy) <= .001, task
    results = Counter()
    for line in (task / "observe.jsonl").read_text().splitlines():
        _, kind, data = json.loads(line)
        if kind != "action_result":
            continue
        channel, _, status, value = data
        assert status == 4, (task, data)
        if channel == "/hand_controller/follow_joint_trajectory":
            assert value["error_code"] == 0
            results["hand"] += 1
        elif channel == "/gripper_controller/gripper_cmd":
            assert value["reached_goal"] and not value["stalled"]
            results["gripper"] += 1
        elif channel == "/execute_task_solution":
            assert value["error_code"]["val"] == 1
            results["MTC"] += 1
    assert results == {"hand": 7, "gripper": 3, "MTC": 1}, task
    target_scene(task / "plan-start.cdr", target, True)
    placed = target_scene(task / "execution-end.cdr", target, False)
    return dict(task=task.name, target=target, version=int(revision.split("=")[1]),
                candidates=len(list(task.glob("candidate_*.txt"))), selected=selected,
                samples=int(match[1]), distance_samples=int(match[2]), minimum_mm=1000*float(match[3]),
                closest=match[4], lift_mm=1000*fk["lift"]["delta"][2],
                retreat_mm=1000*fk["retreat"]["delta"][2], home=fk["home_ok"],
                placed=placed, xy_mm=1000*math.hypot(*fk["placement_error"][:2]), actions=results)


tasks = sorted(run.glob("task-*"), key=lambda p: int(p.name.split("-")[1]))
rows = [task_results(task) for task in tasks if (task / "runtime-fk.json").is_file()]
for row in rows:
    print(json.dumps(row))
assert [r["target"] for r in rows] == ["Cylinder", "Sphere", "Cylinder", "Sphere"]
assert all(x["version"] < y["version"] for x,y in zip(rows,rows[1:]))
assert {line.split()[1] for line in log if line.startswith("PASS ")} == {
    f"T{i:02d}" for i in range(1,15)
}
baseline = read_scene(tasks[0] / "plan-start.cdr").allowed_collision_matrix
for operation in sorted((*run.glob("switch-*/after.cdr"), *run.glob("reset-*/after.cdr")),
                        key=lambda p: int(p.parent.name.split("-")[1])):
    snapshot = read_scene(operation)
    obj = next(o for o in snapshot.world.collision_objects if o.id == "object")
    name = next(name for name, (kind, _, _) in kinds.items() if kind == obj.primitives[0].type)
    target_scene(operation, name, True)
    assert snapshot.allowed_collision_matrix == baseline, operation
    expected = {"base_link_to_link1": 0, "link1_to_link2": 0, "link2_to_link3": 1.5708,
                "link3_to_link4": 0, "link4_to_link5": 0, "link5_to_gripper_link": 0}
    q = dict(zip(snapshot.robot_state.joint_state.name, snapshot.robot_state.joint_state.position))
    error = max(abs(q[joint]-value) for joint,value in expected.items())
    assert error <= 0.001, operation
    print(json.dumps(dict(operation=operation.parent.name, verified_target=name, home_close_error=error)))
stop = next(p for p in tasks if (p / "stop-sample-a.cdr").is_file())
samples = [read_scene(stop/f"stop-sample-{side}.cdr").robot_state.joint_state for side in "ab"]
positions = [dict(zip(sample.name,sample.position)) for sample in samples]
delta = max(abs(q-positions[1][name]) for name,q in positions[0].items())
assert delta <= 0.0001 and "STOP VERIFIED" in events
assert "status=5 MoveIt=-7 cancel_sent=1 cancel_accepted=1" in (stop/"action.log").read_text()
print(json.dumps(dict(stop=stop.name, max_stationary_delta_rad=delta)))
