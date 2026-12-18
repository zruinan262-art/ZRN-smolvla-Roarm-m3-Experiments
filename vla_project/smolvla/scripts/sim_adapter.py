"""Read-only observation and action admission for the standalone CPU demo."""
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import yaml

WORKSPACE = Path(__file__).resolve().parents[3]
ROARM = WORKSPACE / "src/roarm_main"
DESCRIPTION = ROARM / "roarm_description/urdf/roarm_m3/roarm_m3.xacro"
MOVEIT = ROARM / "roarm_moveit/config/roarm_m3"
FEATURES = ("base.pos", "shoulder.pos", "elbow.pos", "wrist.pos", "roll.pos", "gripper.pos")


def joint_audit():
    controller = yaml.safe_load((MOVEIT / "ros2_controllers.yaml").read_text())
    names = controller["hand_controller"]["ros__parameters"]["joints"]
    names = [*names, controller["gripper_controller"]["ros__parameters"]["joint"]]
    robot = ElementTree.parse(DESCRIPTION).getroot()
    home = ElementTree.parse(MOVEIT / "roarm_m3.srdf").find("./group_state[@name='home']")
    home_values = {j.attrib["name"]: float(j.attrib["value"]) for j in home}
    result = []
    for feature, name in zip(FEATURES, names, strict=True):
        joint = robot.find(f"./joint[@name='{name}']")
        result.append({"dataset_field": feature, "candidate_joint": name,
                       "axis": joint.find("axis").attrib["xyz"],
                       "origin": joint.find("origin").attrib,
                       "limits_rad": [float(joint.find("limit").attrib[k]) for k in ("lower", "upper")],
                       "srdf_home_rad": home_values.get(name)})
    return result


def observation(front, wrist, state, task):
    # A non-real-time step stamps both images and state with one snapshot identifier.
    if len({front[0], wrist[0], state[0]}) != 1:
        raise ValueError("unsynchronized snapshot")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("empty task")
    values = np.asarray(state[1], dtype=np.float32)
    if values.shape != (6,) or not np.isfinite(values).all():
        raise ValueError("invalid state")
    batch = {"observation.state": values, "task": task}
    for camera, sample in (("front", front), ("wrist", wrist)):
        image = np.asarray(sample[1])
        if image.shape != (480, 640, 3) or image.dtype != np.uint8:
            raise ValueError(f"invalid {camera} RGB frame")
        batch[f"observation.images.{camera}"] = image.transpose(2, 0, 1).astype(np.float32) / 255
    return batch


class ActionAdapter:
    """Dry-run diagnostics. This class cannot emit a controller command."""

    def __init__(self):
        self.limits = np.array([item["limits_rad"] for item in joint_audit()])
        self.reset()

    def reset(self):
        self.epoch = getattr(self, "epoch", 0) + 1
        self.stopped = False

    def stop(self):
        self.stopped = True

    def screen(self, actions, epoch, elapsed_s, deadline_s):
        if self.stopped:
            return "STOPPED"
        if epoch != self.epoch:
            return "STALE_EPOCH"
        if not np.isfinite([elapsed_s, deadline_s]).all() or not 0 <= elapsed_s < deadline_s:
            return "DEADLINE_EXCEEDED"
        if actions.shape != (1, 50, 6) or not np.isfinite(actions).all():
            return "INVALID_ACTION"
        return "MAPPING_NOT_VERIFIED"

    def inspect_robot_units(self, current, target):
        # Only explicitly synthetic radian fixtures use these bounds.
        for data in (current, target):
            if data.shape != (6,) or not np.isfinite(data).all():
                return "INVALID_ACTION"
            if np.any(data < self.limits[:, 0]) or np.any(data > self.limits[:, 1]):
                return "JOINT_LIMIT"
        if np.max(np.abs(target - current)) > 0.05:
            return "STEP_LIMIT"
        return "COLLISION_CHECK_UNAVAILABLE"
