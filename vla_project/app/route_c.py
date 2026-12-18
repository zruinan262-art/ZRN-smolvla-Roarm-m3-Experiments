"""路线 C 的设备无关关节顺序、单位和观测来源。"""
from dataclasses import dataclass
import math

JOINTS = ("base_link_to_link1", "link1_to_link2", "link2_to_link3",
          "link3_to_link4", "link4_to_link5", "link5_to_gripper_link")


def joint_names(width):
    if width == 6:
        return JOINTS
    if width == 12:
        return tuple(f"{arm}.{name}" for arm in ("left", "right") for name in JOINTS)
    raise ValueError("只支持单臂六维及双臂十二维")


@dataclass(frozen=True)
class ObservationContext:
    source: str
    joints: tuple[str, ...]
    unit: str
    camera_ids: dict[str, str]
    sample_time_ns: int
    clock: str

    def validate(self, width, images):
        if self.source not in ("SIMULATION_DATA", "REAL_DATA", "MOCK_DATA"):
            raise ValueError("未知观测来源")
        if (not isinstance(self.joints, (tuple, list)) or tuple(self.joints) != joint_names(width)
                or self.unit not in ("radian", "degree") or not isinstance(self.camera_ids, dict)
                or set(self.camera_ids) != set(images)
                or any(not isinstance(name, str) or not name.strip() for name in self.camera_ids.values())
                or len(set(self.camera_ids.values())) != len(images)):
            raise ValueError("关节顺序、单位或相机映射不匹配")
        if type(self.sample_time_ns) is not int or self.sample_time_ns < 0:
            raise ValueError("采样时间无效")
        expected = "simulation" if self.source == "SIMULATION_DATA" else "monotonic"
        if self.clock != expected:
            raise ValueError("来源与时钟域不一致")


def absolute_joint_target(values, present, names, unit, semantics, *, backend_unit):
    """在设备边界显式转换；增量以同单位当前反馈为基准。"""
    from .observation import vector

    width = len(present)
    if tuple(names) != joint_names(width):
        raise ValueError("动作关节顺序不匹配")
    if unit not in ("radian", "degree") or backend_unit not in ("radian", "degree"):
        raise ValueError("动作角度单位未知")
    if semantics not in ("absolute_joint", "delta_joint"):
        raise ValueError("动作目标语义未知")
    target = vector(values, width)
    if unit != backend_unit:
        convert = math.radians if backend_unit == "radian" else math.degrees
        target = tuple(map(convert, target))
    feedback = vector(present, width)
    return vector(tuple(a + b for a, b in zip(feedback, target)) if semantics == "delta_joint" else target, width)
