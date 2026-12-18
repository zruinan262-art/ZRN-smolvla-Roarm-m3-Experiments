"""Read captured CDR and controller feedback without opening a ROS graph."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

from moveit_msgs.msg import PlanningScene
from rclpy.serialization import deserialize_message
from shape_msgs.msg import SolidPrimitive


def scene(path):
    return deserialize_message(path.read_bytes(), PlanningScene)


def inspect_sphere(path, expected_z):
    snapshot = scene(path)
    assert not snapshot.robot_state.attached_collision_objects, path
    sphere = next(obj for obj in snapshot.world.collision_objects if obj.id == "object")
    assert len(sphere.primitives) == 1, path
    geom = sphere.primitives[0]
    assert geom.type == SolidPrimitive.SPHERE and list(geom.dimensions) == [0.010], path
    xyz = (sphere.pose.position.x, sphere.pose.position.y, sphere.pose.position.z)
    assert abs(xyz[2] - expected_z) <= 0.001, path
    return xyz


def review(task, plan_log):
    fk = json.loads((task / "runtime-fk.json").read_text())
    traces = [p.read_text() for p in sorted(task.glob("candidate_*.txt"))]
    passes = [re.search(r"^REVIEW PASS samples=(\d+) distance_samples=(\d+) min_m=\S+ pair=\S+", t, re.M)
              for t in traces]
    chosen = int(plan_log.split("Selected Solution: ")[1].split()[0])
    text = (task / f"candidate_{chosen}.txt").read_text()
    match = re.search(r"^REVIEW PASS samples=(\d+) distance_samples=(\d+) min_m=(\S+) pair=(\S+)", text, re.M)
    assert match and float(match[3]) >= 0.002, task
    results = Counter()
    with (task / "observe.jsonl").open() as log:
        for line in log:
            _, kind, data = json.loads(line)
            if kind != "action_result":
                continue
            name, _, status, result = data
            assert status == 4, (task, data)
            if name == "/hand_controller/follow_joint_trajectory":
                assert result["error_code"] == 0
                results["hand"] += 1
            elif name == "/gripper_controller/gripper_cmd":
                assert result["reached_goal"] and not result["stalled"]
                results["gripper"] += 1
            elif name == "/execute_task_solution":
                assert result["error_code"]["val"] == 1
                results["MTC"] += 1
    assert results == {"hand": 7, "gripper": 3, "MTC": 1}, task
    placed = inspect_sphere(task / "execution-end.cdr", 0.1601)
    inspect_sphere(task / "plan-start.cdr", 0.1600)
    assert fk["home_ok"]
    for axis in ("lift", "retreat"):
        dx, dy, dz = fk[axis]["delta"]
        assert abs(dz - 0.030) <= 0.001 and math.hypot(dx, dy) <= 0.001, task
    return {
        "task": str(task), "planned": len(traces), "selected": chosen,
        "safe_count": sum(m is not None for m in passes),
        "rejected": sum("REVIEW REJECT" in t for t in traces),
        "unchecked": sum("SKIP higher cost" in t for t in traces),
        "min_mm": float(match[3]) * 1000, "pair": match[4],
        "samples": int(match[1]), "distance_samples": int(match[2]),
        "lift_mm": fk["lift"]["delta"][2] * 1000,
        "retreat_mm": fk["retreat"]["delta"][2] * 1000,
        "placed_m": placed, "xy_error_mm": math.hypot(*fk["placement_error"][:2]) * 1000,
        "home_ok": fk["home_ok"], "successful_actions": results,
    }


for argument in sys.argv[1:]:
    run = Path(argument)
    log = (run / "development.log").read_text().splitlines()
    for task in sorted(run.glob("task-*")):
        if not (task / "runtime-fk.json").is_file():
            continue
        safety = next(line for line in log if line.startswith("SAFE SAFE") and str(task.resolve()) in line)
        result = review(task, safety)
        planned = next(line for line in log if line.startswith("PLANNED PLANNED") and str(task.resolve()) in line)
        result["planning_s"] = float(re.search(r"Planning Solutions: \d+ in ([\d.]+) s", planned)[1])
        print(json.dumps(result))
    for reset in sorted(run.glob("reset-*/after.cdr")):
        xyz = inspect_sphere(reset, 0.1600)
        assert xyz == (0.300, 0.0, 0.160), reset
