"""名称绑定与离线 Leader 遥操作，使用既有 Follower 安全控制器。"""
import math

from .control import Action
from .observation import vector

from .route_c import JOINTS


def ordered_joints(names, values, unit: str) -> tuple[float, ...]:
    if len(names) != len(JOINTS) or set(names) != set(JOINTS):
        raise ValueError("关节名称必须完整且唯一")
    if unit not in ("radian", "degree"):
        raise ValueError("关节单位必须为 radian 或 degree")
    by_name = dict(zip(names, vector(values, 6)))
    return tuple(math.degrees(by_name[name]) if unit == "radian" else by_name[name]
                 for name in JOINTS)


class MockLeaderPolicy:
    """reader 返回模拟关节名称、位置和单位。不会打开设备。"""
    def __init__(self, reader) -> None:
        self.reader = reader

    def reset(self, session: str) -> None:
        self.session = session

    def predict(self, obs) -> Action:
        if obs.session != self.session:
            raise ValueError("Leader 会话错误")
        # 数值用于模拟空间。硬件路径需经相应权限及真实校准。
        return Action(ordered_joints(*self.reader()), "mock", "mock_unit", "absolute_joint",
                      obs.session, obs.seq, obs.timestamp, .5)
