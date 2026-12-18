"""REAL 配置转换。这里只构造 Python 适配对象，设备仍处于断开和锁定状态。"""
import math

from .control import ActionAdapter, Calibration, SafetyController
from .hardware import ArmPort, OpenCVCamera, RoArmRobot


def prepare_real(cfg: dict) -> tuple[RoArmRobot, dict[str, OpenCVCamera], SafetyController]:
    if (cfg.get("mode") != "REAL" or cfg.get("auto_unlock") is not False
            or cfg.get("action_unit") != "degree" or cfg.get("action_semantics") != "absolute_joint"):
        raise ValueError("REAL 动作单位、语义或解锁设置待核实")
    period = cfg.get("control_period_seconds")
    if type(period) not in (int, float) or not math.isfinite(period) or period <= 0:
        raise ValueError("REAL 控制周期待校准")
    order = tuple(cfg["arm_order"])
    if set(cfg["arms"]) != set(order):
        raise ValueError("REAL 机械臂顺序与配置不匹配")
    robot = RoArmRobot({arm: ArmPort(**cfg["arms"][arm]) for arm in order})
    robot.check_config()
    cameras = {key: OpenCVCamera(**value) for key, value in cfg["cameras"].items()}
    if not cfg["camera_mapping"] or set(cfg["camera_mapping"].values()) != set(cameras):
        raise ValueError("REAL 相机映射待校准")
    recorded = cfg["calibration"]
    cal = Calibration(**{key: tuple(recorded[key]) for key in
                         ("lower", "upper", "max_delta", "signs", "zero")},
                      gripper_verified=recorded["gripper_verified"])
    safety = SafetyController(ActionAdapter(order, cal), True, cfg["action_max_age_seconds"])
    return robot, cameras, safety
