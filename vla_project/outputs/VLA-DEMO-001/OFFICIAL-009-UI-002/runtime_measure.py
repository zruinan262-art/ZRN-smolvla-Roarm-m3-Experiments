"""从 Mock 实测关节状态和规划场景附着变换复算世界坐标。"""
import json
import sys
import xml.etree.ElementTree as ET

import numpy as np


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
attached = [(t, item) for t, data in scenes for item in data[2]
            if item["link_name"] == "hand_tcp" and item["object"]["id"] == "object"]
assert len(hand) == 7 and len(gripper) == 3 and len(overall) == 1 and attached,     (len(hand), len(gripper), overall, len(attached))
assert overall[0][2] == 4 and overall[0][3]["error_code"]["val"] == 1
attach_t, item = attached[0]
obj = item["object"]
offset = pose_matrix(obj["pose"]) @ pose_matrix(obj["primitive_poses"][0])
released = [(t, obj) for t, data in scenes if t > attach_t and not data[2]
            for obj in data[1] if obj["id"] == "object"]
assert released, "missing released target"
release_t, obj = released[0]


def at(stamp):
    t, q = min(joints, key=lambda record: abs(record[0] - stamp))
    assert abs(t - stamp) <= 0.03, (stamp, t)
    return fk(chain, q)


lift = measure(at(hand[1]) @ offset, at(hand[2]) @ offset)
retreat = measure(at(hand[4]), at(hand[5]))
target_type = sys.argv[3]
kind, target_z = {"Cylinder": (3, 0.1751), "Sphere": (2, 0.1601)}[target_type]
assert obj["primitives"][0]["type"] == kind, obj
target = np.array([0.2, 0.2, target_z])
placed = (pose_matrix(obj["pose"]) @ pose_matrix(obj["primitive_poses"][0]))[:3, 3]
home = joints[-1][1]
arm_names = ("base_link_to_link1", "link1_to_link2", "link2_to_link3", "link3_to_link4", "link4_to_link5")
home_ok = max(abs(home[n]-goal) for n, goal in zip(arm_names, (0, 0, 1.5708, 0, 0))) <= 0.001
result = {"lift": lift, "retreat": retreat, "placed": placed.tolist(),
          "placement_error": (placed-target).tolist(), "home": home, "home_ok": home_ok,
          "hand_successes": len(hand), "gripper_successes": len(gripper), "mtc": overall[0]}
print(json.dumps(result, ensure_ascii=False, indent=2))
for segment in (lift, retreat):
    assert abs(segment["delta"][2]-0.03) <= 0.001 and np.linalg.norm(segment["delta"][:2]) <= 0.001
assert home_ok and abs(placed[2] - target[2]) <= 0.001
