"""设备接口。真实驱动直到显式 connect 才导入和构造。"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .observation import Frame, vector


class DeviceError(RuntimeError):
    """连接、读写或设备配置失败。"""


class RobotBase(ABC):
    def __init__(self, arms: tuple[str, ...]) -> None:
        if len(arms) not in (1, 2) or len(set(arms)) != len(arms) or not all(arms):
            raise ValueError("需要一个或两个唯一的机械臂名称")
        self.arms = arms
        self.width = len(arms) * 6

    @abstractmethod
    def connect(self) -> None: ...
    @abstractmethod
    def disconnect(self) -> None: ...
    @abstractmethod
    def read(self) -> tuple[float, ...]: ...
    @abstractmethod
    def send(self, targets: dict[str, tuple[float, ...]]) -> None: ...


class MockRobot(RobotBase):
    def __init__(self, arms: tuple[str, ...]) -> None:
        super().__init__(arms)
        self.connected = False
        self.fail_next = False
        self.history: list[dict[str, tuple[float, ...]]] = []
        self.state = (0.0,) * self.width

    def connect(self) -> None:
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False

    def _check(self) -> None:
        if not self.connected:
            raise DeviceError("MOCK 未连接")
        if self.fail_next:
            self.fail_next = False
            raise DeviceError("模拟通信异常")

    def read(self) -> tuple[float, ...]:
        self._check()
        return self.state

    def send(self, targets: dict[str, tuple[float, ...]]) -> None:
        self._check()
        if set(targets) != set(self.arms):
            raise DeviceError("机械臂集合不匹配")
        checked = {arm: vector(targets[arm], 6) for arm in self.arms}
        self.state = tuple(v for arm in self.arms for v in checked[arm])
        self.history.append(checked)


@dataclass(frozen=True)
class ArmPort:
    port: str | None
    baudrate: int | None
    role: str | None
    speed: int | None
    acceleration: int | None


class RoArmRobot(RobotBase):
    def __init__(self, ports: dict[str, ArmPort]) -> None:
        super().__init__(tuple(ports))
        self.ports = dict(ports)
        self.devices: dict = {}
        self._permit = None
        self.connection_generation = 0

    def check_config(self) -> None:
        for cfg in self.ports.values():
            if (not cfg.port or type(cfg.baudrate) is not int or cfg.baudrate <= 0
                    or cfg.role != "follower" or type(cfg.speed) is not int or cfg.speed <= 0
                    or type(cfg.acceleration) is not int or cfg.acceleration <= 0):
                raise DeviceError("REAL 需要核实串口、波特率、角色、速度和加速度")
        if len({p.port for p in self.ports.values()}) != len(self.arms):
            raise DeviceError("REAL 串口重复")

    def connect(self) -> None:
        self.check_config()
        if self.devices:
            raise DeviceError("设备已连接")
        try:
            from roarm_sdk.roarm import roarm
            for arm, cfg in self.ports.items():
                self.devices[arm] = roarm(roarm_type="roarm_m3", port=cfg.port, baudrate=cfg.baudrate)
            self.read()  # 只读连接探测
        except Exception as exc:
            try:
                self.disconnect()
            except DeviceError as cleanup:
                raise DeviceError(f"RoArm 连接检查失败：{exc}；{cleanup}") from exc
            raise DeviceError(f"RoArm 连接检查失败：{exc}") from exc

    def disconnect(self) -> None:
        self._permit = None
        self.connection_generation += 1
        devices, self.devices = self.devices, {}
        errors = []
        for device in devices.values():
            try:
                device.disconnect()
            except Exception as exc:
                errors.append(str(exc))
        if errors:
            raise DeviceError(f"关闭 RoArm 失败：{errors}")

    def read(self) -> tuple[float, ...]:
        if tuple(self.devices) != self.arms:
            raise DeviceError("REAL 连接检查未完成")
        try:
            return tuple(value for arm in self.arms
                         for value in vector(tuple(self.devices[arm].joints_angle_get()), 6))
        except Exception as exc:
            self._permit = None
            raise DeviceError(f"RoArm 状态读取失败：{exc}") from exc

    def send(self, targets: dict[str, tuple[float, ...]]) -> None:
        if self._permit is None or tuple(self.devices) != self.arms:
            raise DeviceError("REAL 动作锁定")
        # 许可绑定本次控制器已验证的目标，消耗后不能重放。
        permit, self._permit = self._permit, None
        if targets != permit or set(targets) != set(self.arms):
            raise DeviceError("REAL 目标与本次许可不符")
        checked = {arm: vector(targets[arm], 6) for arm in self.arms}
        try:
            for arm, angles in checked.items():
                cfg = self.ports[arm]
                self.devices[arm].joints_angle_ctrl(angles=list(angles), speed=cfg.speed,
                                                   acc=cfg.acceleration)
        except Exception as exc:
            raise DeviceError(f"RoArm 发送失败，可能有部分机械臂已接收：{exc}") from exc


class CameraBase(ABC):
    @abstractmethod
    def connect(self) -> None: ...
    @abstractmethod
    def read(self) -> Frame: ...
    @abstractmethod
    def disconnect(self) -> None: ...


class MockCamera(CameraBase):
    def __init__(self) -> None:
        self.connected = False

    def connect(self) -> None:
        self.connected = True

    def read(self) -> Frame:
        if not self.connected:
            raise DeviceError("MOCK 相机未连接")
        return Frame(2, 2, bytes(range(12)))

    def disconnect(self) -> None:
        self.connected = False


class OpenCVCamera(CameraBase):
    def __init__(self, index: int | None, width: int | None, height: int | None,
                 fps: int | None) -> None:
        self.settings = (index, width, height, fps)
        self.camera = None
        self.cv = None

    def connect(self) -> None:
        index, width, height, fps = self.settings
        if (type(index) is not int or index < 0
                or any(type(x) is not int or x <= 0 for x in (width, height, fps))):
            raise DeviceError("相机编号、分辨率和帧率待校准")
        if self.camera is not None:
            raise DeviceError("相机已连接")
        try:
            import cv2
            self.cv = cv2
            self.camera = cv2.VideoCapture(index)
            if not self.camera.isOpened():
                raise DeviceError("相机打开失败")
            for prop, value in ((cv2.CAP_PROP_FRAME_WIDTH, width),
                                (cv2.CAP_PROP_FRAME_HEIGHT, height), (cv2.CAP_PROP_FPS, fps)):
                self.camera.set(prop, value)
            if abs(self.camera.get(cv2.CAP_PROP_FPS) - fps) > 0.5:
                raise DeviceError("相机实际帧率与配置不符")
        except Exception as exc:
            self.disconnect()
            raise DeviceError(f"相机初始化失败：{exc}") from exc

    def read(self) -> Frame:
        if self.camera is None:
            raise DeviceError("相机尚未连接")
        ok, bgr = self.camera.read()
        if not ok:
            raise DeviceError("相机读取失败")
        _, width, height, _ = self.settings
        if bgr.shape != (height, width, 3) or str(bgr.dtype) != "uint8":
            raise DeviceError("相机实际帧格式与配置不符")
        return Frame(height, width, self.cv.cvtColor(bgr, self.cv.COLOR_BGR2RGB).tobytes())

    def disconnect(self) -> None:
        if self.camera is not None:
            self.camera.release()
            self.camera = None
