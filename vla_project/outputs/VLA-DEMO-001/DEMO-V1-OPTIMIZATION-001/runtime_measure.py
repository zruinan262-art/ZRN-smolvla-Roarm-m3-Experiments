"""从 Mock 实测关节状态和规划场景附着变换复算世界坐标。"""
import json
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import yaml
from moveit_task_constructor_msgs.msg import TaskDescription
from rclpy.serialization import deserialize_message


def rotation(axis, angle):
    axis = np.asarray(axis, dtype=float)
    cross = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + np.sin(angle) * cross + (1 - np.cos(angle)) * (cross @ cross)


def transform(xyz, linear):
    result = np.eye(4)
    result[:3, :3] = linear
    result[:3, 3] = xyz
    return result


def pose_matrix(pose):
    v = pose["position"]
    q = pose["orientation"]
    axis = np.array([q["x"], q["y"], q["z"]])
    magnitude = np.linalg.norm(axis)
    rot = rotation(axis / magnitude, 2 * np.arctan2(magnitude, q["w"])) if magnitude else np.eye(3)
    return transform([v["x"], v["y"], v["z"]], rot)


def chain_from_urdf(path):
    urdf = ET.parse(path).getroot()
    by_child = {element.find("child").get("link"): element for element in urdf.findall("joint")}
    link = "hand_tcp"
    chain = []
    while link != "world":
        joint = by_child[link]
        origin = joint.find("origin")
        roll, pitch, yaw = map(float, origin.get("rpy").split())
        xyz = list(map(float, origin.get("xyz").split()))
        base = transform(xyz, rotation([0, 0, 1], yaw) @ rotation([0, 1, 0], pitch) @ rotation([1, 0, 0], roll))
        axis = list(map(float, joint.find("axis").get("xyz").split()))
        chain.append((base, axis, joint.get("name") if joint.get("type") != "fixed" else None))
        link = joint.find("parent").get("link")
    return list(reversed(chain))


def fk(chain, positions):
    result = np.eye(4)
    for base, axis, joint in chain:
        result = result @ base
        if joint:
            result = result @ transform([0, 0, 0], rotation(axis, positions[joint]))
    return result


def measure(first, second):
    delta = second[:3, 3] - first[:3, 3]
    angle = np.arccos(np.clip((np.trace(first[:3, :3].T @ second[:3, :3]) - 1) / 2, -1, 1))
    return {"start": first[:3, 3].tolist(), "end": second[:3, 3].tolist(),
            "delta": delta.tolist(), "rotation_rad": float(angle)}


chain = chain_from_urdf(sys.argv[1])
with open(sys.argv[2], encoding="utf-8") as stream:
    rows = [json.loads(line) for line in stream if line.startswith("[")]
joints = [(t, data) for t, kind, data in rows if kind == "joint_states"]
hand = [t for t, kind, data in rows if kind == "action_result" and
        data[0] == "/hand_controller/follow_joint_trajectory" and data[2] == 4 and data[3]["error_code"] == 0]
gripper = [data for _, kind, data in rows if kind == "action_result" and
           data[0] == "/gripper_controller/gripper_cmd" and data[2] == 4 and data[3]["reached_goal"]]
overall = [data for _, kind, data in rows if kind == "action_result" and data[0] == "/execute_task_solution"]
scenes = [(t, data) for t, kind, data in rows if kind == "/monitored_planning_scene" and not data[0]]
target_id, goal_y = sys.argv[3], float(sys.argv[4])
other_id = "vision_02" if target_id in ("vision_01","vision_03") else "vision_01"
other_history = []
for t, data in scenes:
    other = [obj for obj in data[1] if obj["id"] == other_id]
    assert len(other) == 1 and all(x["object"]["id"] != other_id for x in data[2])
    other_history.append([t, (pose_matrix(other[0]["pose"]) @ pose_matrix(other[0]["primitive_poses"][0])).tolist()])
assert other_history and all(np.allclose(matrix, other_history[0][1], atol=1e-9, rtol=0)
                             for _, matrix in other_history)
attached = [(t, item) for t, data in scenes for item in data[2]
            if item["link_name"] == "hand_tcp" and item["object"]["id"] == target_id]
stages_path = Path(sys.argv[2]).with_name("stages.cdr")
description = deserialize_message(stages_path.read_bytes(), TaskDescription)
expected_hand = 8 if any(stage.name == "return clearance waypoint" for stage in description.stages) else 7
assert len(hand) == expected_hand and len(gripper) == 3 and len(overall) == 1 and attached,     (len(hand), len(gripper), overall, len(attached))
assert overall[0][2] == 4 and overall[0][3]["error_code"]["val"] == 1
attach_t, item = attached[0]
obj = item["object"]
offset = pose_matrix(obj["pose"]) @ pose_matrix(obj["primitive_poses"][0])
released = [(t, obj) for t, data in scenes if t > attach_t and not data[2]
            for obj in data[1] if obj["id"] == target_id]
assert released, "missing released target"
release_t, obj = released[0]


def at(stamp):
    t, q = min(joints, key=lambda record: abs(record[0] - stamp))
    assert abs(t - stamp) <= 0.03, (stamp, t)
    return fk(chain, q)


lift = measure(at(hand[1]) @ offset, at(hand[2]) @ offset)
retreat = measure(at(hand[4]), at(hand[5]))
kind, target_z = (3, 0.1751) if target_id in ("vision_01","vision_03") else (2, 0.1601)
assert obj["primitives"][0]["type"] == kind, obj
run_config = Path(sys.argv[2]).resolve().parent.parent / "startup.yaml"
with run_config.open() as snapshot:
    goal_x = float(sys.argv[5]) if len(sys.argv) > 5 else yaml.safe_load(snapshot)["/**"]["ros__parameters"]["place_pose"][0]
target = np.array([goal_x, goal_y, target_z])
placed = (pose_matrix(obj["pose"]) @ pose_matrix(obj["primitive_poses"][0]))[:3, 3]
home = joints[-1][1]
arm_names = ("base_link_to_link1", "link1_to_link2", "link2_to_link3", "link3_to_link4", "link4_to_link5")
home_ok = max(abs(home[n]-goal) for n, goal in zip(arm_names, (0, 0, 1.5708, 0, 0))) <= 0.001
result = {"lift": lift, "retreat": retreat, "placed": placed.tolist(),
          "placement_error": (placed-target).tolist(), "target_id": target_id, "non_target_id": other_id,
          "nominal_place": target.tolist(), "non_target_feedback": other_history,
          "target_positions": {"grasp": lift["start"], "lifted": lift["end"],
                               "transfer_end": (at(hand[3]) @ offset)[:3, 3].tolist(),
                               "released": placed.tolist()}, "home": home, "home_ok": home_ok,
          "hand_successes": len(hand), "gripper_successes": len(gripper), "mtc": overall[0]}
if expected_hand == 8:
    result["return_clearance_waypoint"] = measure(at(hand[5]), at(hand[6]))
print(json.dumps(result, ensure_ascii=False, indent=2))
for segment in (lift, retreat):
    assert abs(segment["delta"][2]-0.03) <= 0.001 and np.linalg.norm(segment["delta"][:2]) <= 0.001
assert home_ok and abs(placed[2] - target[2]) <= 0.001
