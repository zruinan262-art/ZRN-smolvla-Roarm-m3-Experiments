"""项目观测契约。帧为 HWC RGB uint8，使用不可变 bytes 保存。"""
import math
from dataclasses import dataclass
from numbers import Real

from .route_c import ObservationContext


def vector(values, width: int) -> tuple[float, ...]:
    if not isinstance(values, (tuple, list)) or len(values) != width:
        raise ValueError(f"期望 {width} 维向量")
    if any(isinstance(x, bool) or not isinstance(x, Real) or not math.isfinite(x) for x in values):
        raise ValueError("向量必须由有限实数组成")
    return tuple(float(x) for x in values)


@dataclass(frozen=True)
class Frame:
    height: int
    width: int
    rgb: bytes

    def validate(self) -> None:
        if (type(self.height) is not int or type(self.width) is not int
                or self.height <= 0 or self.width <= 0
                or not isinstance(self.rgb, bytes) or len(self.rgb) != self.height * self.width * 3):
            raise ValueError("图像必须是完整的 HWC RGB uint8 帧")


@dataclass(frozen=True)
class Observation:
    state: tuple[float, ...]
    images: dict[str, Frame]
    task: str
    timestamp: float
    session: str
    seq: int
    context: ObservationContext | None = None

    def validate(self, width: int) -> None:
        vector(self.state, width)
        if not isinstance(self.images, dict) or not self.images:
            raise ValueError("至少需要一路配置的图像")
        for key, frame in self.images.items():
            if not isinstance(key, str) or not key.startswith("observation.images.") or not key.split(".")[-1]:
                raise ValueError("无效图像字段")
            if not isinstance(frame, Frame):
                raise ValueError("图像字段必须包含 Frame")
            frame.validate()
        if not isinstance(self.task, str) or not self.task.strip():
            raise ValueError("task 必须是完整的非空指令")
        if (not isinstance(self.session, str) or not self.session
                or type(self.seq) is not int or self.seq < 0 or vector([self.timestamp], 1)[0] <= 0):
            raise ValueError("无效会话、请求序号或时间戳")
        if self.context is not None:
            self.context.validate(width, self.images)

    def batch(self, torch):
        # 保存后的策略已负责状态归一化。这里只转换 RGB 和批次轴。
        return {"observation.state": torch.tensor([self.state], dtype=torch.float32),
                "task": [self.task], **{
                    key: torch.frombuffer(bytearray(f.rgb), dtype=torch.uint8)
                    .reshape(f.height, f.width, 3).permute(2, 0, 1).unsqueeze(0).float() / 255
                    for key, f in self.images.items()}}


def capture(robot, cameras, mapping: dict[str, str], task: str, stamp: float,
            session: str, seq: int, state_transform=None, *, context=None) -> Observation:
    """mapping 的键为 checkpoint 字段，值为本地相机名称。"""
    if not mapping or any(name not in cameras for name in mapping.values()):
        raise ValueError("相机映射缺失或引用未知设备")
    state = robot.read()
    if state_transform is not None:
        state = state_transform(state)
    obs = Observation(state, {key: cameras[name].read() for key, name in mapping.items()},
                      task, stamp, session, seq, context)
    obs.validate(robot.width)
    return obs
