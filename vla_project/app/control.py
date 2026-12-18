"""动作契约、队列和失效即锁定的控制器。"""
from collections import deque
from dataclasses import dataclass
import math
from threading import RLock
import time

from .hardware import DeviceError, RoArmRobot
from .observation import Observation, vector


class SafetyError(RuntimeError):
    """动作未满足执行条件。"""


@dataclass(frozen=True)
class Action:
    values: tuple[float, ...]
    source: str
    unit: str
    semantics: str
    session: str
    seq: int
    timestamp: float
    ttl: float


@dataclass(frozen=True)
class ActionChunk:
    chunk_id: str
    task: str
    generated_at: float
    actions: tuple[Action, ...]

    def validate(self, obs: Observation, width: int, now: float) -> None:
        if (self.chunk_id != f"{obs.session}:{obs.seq}" or self.task != obs.task
                or not 1 <= len(self.actions) <= 50
                or not obs.timestamp <= vector([self.generated_at], 1)[0] <= now):
            raise SafetyError("chunk 标识、任务、时间或长度无效")
        for action in self.actions:
            stamp, ttl = vector([action.timestamp, action.ttl], 2)
            if type(action.seq) is not int or not 0 <= now - stamp < ttl:
                raise SafetyError("chunk 含过期动作或无效序号")
            if (action.session, action.seq, action.timestamp) != (obs.session, obs.seq, obs.timestamp):
                raise SafetyError("chunk 动作与原观测不匹配")
            vector(action.values, width)


@dataclass(frozen=True)
class Calibration:
    """限位和步长约束采用下发 SDK 的单位及顺序，夹爪必须显式校准。"""
    lower: tuple[float, ...]
    upper: tuple[float, ...]
    max_delta: tuple[float, ...]
    signs: tuple[float, ...]
    zero: tuple[float, ...]
    gripper_verified: bool

    def validate(self, width: int) -> None:
        for values in (self.lower, self.upper, self.max_delta, self.signs, self.zero):
            vector(values, width)
        if (any(a >= b for a, b in zip(self.lower, self.upper))
                or any(d <= 0 for d in self.max_delta)
                or any(s not in (-1, 1) for s in self.signs)
                or self.gripper_verified is not True):
            raise SafetyError("校准数据缺失或无效")


class ActionAdapter:
    def __init__(self, arms: tuple[str, ...], calibration: Calibration) -> None:
        self.arms = arms
        self.width = 6 * len(arms)
        calibration.validate(self.width)
        self.cal = calibration

    def state_to_model(self, values) -> tuple[float, ...]:
        return tuple((value - offset) * sign for value, sign, offset in
                     zip(vector(values, self.width), self.cal.signs, self.cal.zero))

    def convert(self, values) -> tuple[float, ...]:
        return tuple(value * sign + offset for value, sign, offset in
                     zip(vector(values, self.width), self.cal.signs, self.cal.zero))

    def split(self, values) -> dict[str, tuple[float, ...]]:
        values = vector(values, self.width)
        return {arm: values[i * 6:(i + 1) * 6] for i, arm in enumerate(self.arms)}


class ActionQueue:
    def __init__(self) -> None:
        self._actions: deque[Action] = deque()

    def append(self, action: Action) -> None:
        self._actions.append(action)

    def pop(self) -> Action:
        return self._actions.popleft()

    def clear(self) -> None:
        self._actions.clear()

    def __len__(self) -> int:
        return len(self._actions)


class SafetyController:
    def __init__(self, adapter: ActionAdapter | None, real: bool, max_age: float) -> None:
        if not math.isfinite(max_age) or max_age <= 0:
            raise ValueError("动作最大有效期必须为正")
        self.adapter = adapter
        self.real = real
        self.max_age = max_age
        self.stopped = False
        self.unlocked = False

    def stop(self) -> None:
        self.stopped = True
        self.unlocked = False

    def reset(self) -> None:
        # 复位后 REAL 仍须重新连接检查及显式解锁。
        self.stopped = False
        self.unlocked = False

    def check_position(self, position) -> None:
        if self.adapter is None:
            raise SafetyError("缺少校准")
        cal = self.adapter.cal
        if any(not low <= value <= high for value, low, high in
               zip(vector(position, self.adapter.width), cal.lower, cal.upper)):
            raise SafetyError("关节超限")

    def validate(self, action: Action, obs: Observation, present, previous, now: float):
        if self.stopped or self.adapter is None or (self.real and not self.unlocked):
            raise SafetyError("急停、缺少校准或 REAL 动作锁定")
        if (action.source, action.unit, action.semantics) != (
            ("pi0", "degree", "absolute_joint") if self.real
            else ("mock", "mock_unit", "absolute_joint")
        ):
            raise SafetyError("动作来源、单位或语义不匹配")
        if (action.session, action.seq, action.timestamp) != (obs.session, obs.seq, obs.timestamp):
            raise SafetyError("响应与请求不匹配")
        stamp, ttl, now = vector([action.timestamp, action.ttl, now], 3)
        if not 0 < ttl <= self.max_age or not 0 <= now - stamp < ttl:
            raise SafetyError("动作过期或时间无效")
        target = self.adapter.convert(action.values)
        self.check_position(present)
        self.check_position(target)
        # 同时约束相对反馈和相对上次实际批准目标的变化。
        for reference in (present, previous):
            if reference is not None and any(abs(a - b) > limit for a, b, limit in
                    zip(target, vector(reference, self.adapter.width), self.adapter.cal.max_delta)):
                raise SafetyError("相邻动作变化超限")
        return target


class Controller:
    def __init__(self, robot, policy, safety: SafetyController, clock=time.time,
                 *, period: float = 0.05, monotonic=time.monotonic) -> None:
        if isinstance(robot, RoArmRobot) != safety.real:
            raise ValueError("硬件模式和安全模式不一致")
        if safety.adapter and safety.adapter.arms != robot.arms:
            raise ValueError("控制器与设备顺序不一致")
        self.robot, self.policy, self.safety, self.clock = robot, policy, safety, clock
        if not math.isfinite(period) or period <= 0:
            raise ValueError("控制周期必须为有限正值")
        self.period, self.monotonic = period, monotonic
        self._anchor = None
        self._chunk = None
        self.last_chunk = None
        self._chunk_index = 0
        self._next_due = None
        self.state = "IDLE"
        self.queue = ActionQueue()
        self._lock = RLock()
        self._busy = False
        self.session: str | None = None
        self.seq = -1
        self.previous = None
        self._unlocked_generation: int | None = None

    def unlock_real(self, confirmation: str) -> None:
        with self._lock:
            if (not self.safety.real or self.safety.stopped or confirmation != "UNLOCK REAL"
                    or self.session is None or self.safety.adapter is None or self._busy):
                raise SafetyError("REAL 解锁需要活动会话、校准及显式确认")
            self.safety.unlocked = False
            self.safety.adapter.cal.validate(self.robot.width)
            self.robot.check_config()
            self.safety.check_position(self.robot.read())
            self._unlocked_generation = self.robot.connection_generation
            self.safety.unlocked = True

    def reset(self, session: str) -> None:
        with self._lock:
            if self._busy or not session or session == self.session:
                raise ValueError("复位需要空闲控制器和新的非空会话")
            self.stop()
            self.policy.reset(session)
            self.session, self.seq, self.previous = session, -1, None
            self.safety.reset()
            self.state = "IDLE"
            self._next_due = None
            self.last_chunk = None

    def stop(self) -> None:
        with self._lock:
            self.safety.stop()
            self.queue.clear()
            self._anchor = None
            self._chunk = None
            self.state = "STOPPED"
            if self.safety.real:
                self.robot._permit = None
                self._unlocked_generation = None

    def _check_real_connection(self) -> None:
        if self.safety.real and self._unlocked_generation != self.robot.connection_generation:
            raise SafetyError("REAL 连接已变化，必须重新检查和解锁")

    def step(self, obs: Observation, *, continuous: bool = False) -> Action:
        with self._lock:
            if self._busy:
                self.stop()
                raise SafetyError("同时收到多个控制请求")
            self._busy = True
        try:
            with self._lock:
                if self.safety.stopped or self.safety.adapter is None or (
                        self.safety.real and not self.safety.unlocked):
                    raise SafetyError("动作锁定")
                self._check_real_connection()
                obs.validate(self.robot.width)
                if self.safety.real and obs.context is not None and obs.context.source != "REAL_DATA":
                    raise SafetyError("真实控制拒绝非真实观测")
                if obs.session != self.session or obs.seq <= self.seq:
                    raise SafetyError("会话错误或请求重放")
                if not 0 <= self.clock() - obs.timestamp < self.safety.max_age:
                    raise SafetyError("观测已过期")
                self.state = "OBSERVING"
                if continuous and self._next_due is not None and self.monotonic() < self._next_due:
                    raise SafetyError("控制周期尚未到达")
                if not continuous or (self._anchor is not None and self._anchor.task != obs.task):
                    self.queue.clear()
                    self._anchor = None
                request = continuous and not len(self.queue)
                if request or not continuous:
                    self.state = "INFERRING"
            # 推理不持有控制锁。迟到结果必须通过发送前的急停复检。
            chunk = self.policy.predict_chunk(obs) if request else None
            action = self.policy.predict(obs) if not continuous else None
            if continuous and not request:
                # TCP 是每次请求独立连接，已缓存动作仍需验证远端会话活性。
                check_connection = getattr(self.policy, "check_connection", None)
                if check_connection is not None:
                    check_connection()
            with self._lock:
                if self.safety.stopped:
                    raise SafetyError("推理或控制期间已停止")
                if chunk is not None:
                    chunk.validate(obs, self.robot.width, self.clock())
                    self._anchor, self._chunk, self._chunk_index = obs, chunk, 0
                    for item in chunk.actions:
                        self.queue.append(item)
                if continuous:
                    action = self.queue.pop()
                anchor = self._anchor if continuous else obs
            present = self.robot.read()
            with self._lock:
                self._check_real_connection()
                self.state = "EXECUTING"
                target = self.safety.validate(action, anchor, present, self.previous, self.clock())
                targets = self.safety.adapter.split(target)
                if self.safety.real:
                    self.robot._permit = targets.copy()
                send_guarded = getattr(self.robot, "send_guarded", None) if not self.safety.real else None
                if send_guarded is None:
                    self.robot.send(targets)
                else:
                    send_guarded(targets, action.timestamp + action.ttl)
                self.seq, self.previous = obs.seq, target
                if continuous:
                    self.last_chunk = {"chunk_id": self._chunk.chunk_id, "action_index": self._chunk_index,
                                       "observation_id": action.seq, "session_id": action.session,
                                       "task": self._chunk.task, "generated_at": self._chunk.generated_at,
                                       "expires_at": action.timestamp + action.ttl, "period_seconds": self.period,
                                       "unit": action.unit}
                    self._chunk_index += 1
                    self._next_due = self.monotonic() + self.period
                return action
        except Exception as exc:
            with self._lock:
                was_stopped = self.safety.stopped
                self.stop()
                if not was_stopped:
                    self.state = "ERROR"
            if isinstance(exc, (SafetyError, DeviceError)):
                raise
            raise SafetyError(f"控制周期中断：{exc}") from exc
        finally:
            with self._lock:
                self._busy = False
