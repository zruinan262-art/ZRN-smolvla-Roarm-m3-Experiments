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


