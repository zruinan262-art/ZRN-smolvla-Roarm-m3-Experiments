"""默认运行单臂 MOCK。CLI 不启用真实设备。"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import time
from uuid import uuid4

from .control import ActionAdapter, Calibration, Controller, SafetyController
from .data import DatasetRecorder
from .hardware import MockCamera, MockRobot
from .observation import capture
from .policy import MockPolicy
from .transport import MemoryLoopback, PolicyClient, PolicyServer, PolicyService


def run_mock(config: dict, steps: int, loopback: str | None, task: str, output: Path | None = None) -> dict:
    if config.get("mode") != "MOCK":
        raise ValueError("入口只启动 MOCK，REAL 配置用于现场校准准备")
    if steps <= 0:
        raise ValueError("步数必须为正")
    robot = MockRobot(tuple(config["arm_order"]))
    width = robot.width
    # 这些限位仅用于测试，单位为 mock_unit。
    cal = Calibration((-1.0,) * width, (1.0,) * width, (0.1,) * width,
                      (1.0,) * width, (0.0,) * width, True)
    cameras = {name: MockCamera() for name in config["cameras"]}
    with ExitStack() as stack:
        robot.connect()
        stack.callback(robot.disconnect)
        for camera in cameras.values():
            camera.connect()
            stack.callback(camera.disconnect)
        if loopback == "memory":
            transport = MemoryLoopback(PolicyService(lambda: MockPolicy(width), width))
            stack.callback(transport.close)
            policy = PolicyClient(0, width, loopback=transport)
            stack.callback(policy.close)
        elif loopback == "tcp":
            server = stack.enter_context(PolicyServer(lambda: MockPolicy(width), width).start())
            policy = PolicyClient(server.server_address[1], width)
            stack.callback(policy.close)
        else:
            policy = MockPolicy(width)
        controller = Controller(robot, policy, SafetyController(ActionAdapter(robot.arms, cal), False, 1.0))
        recorder = DatasetRecorder(width, capacity=steps)
        session = uuid4().hex
        controller.reset(session)
        for seq in range(steps):
            obs = capture(robot, cameras, config["camera_mapping"], task, time.time(), session, seq)
            recorder.append(obs, controller.step(obs))
        if output is not None:
            recorder.write_mock(output)
        return {"mode": "MOCK", "source": "mock", "dimension": width, "steps": len(robot.history),
                "transport": {"tcp": "127.0.0.1", "memory": "memory-json-loopback"}.get(loopback, "in-process"), "last": robot.history[-1]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "config/mock.json")
    parser.add_argument("--steps", type=int, default=3)
    parser.add_argument("--task", default="抓取蓝色方块并放入托盘。")
    parser.add_argument("--loopback", nargs="?", const="tcp", choices=("tcp", "memory"))
    parser.add_argument("--mock-output", type=Path)
    args = parser.parse_args()
    try:
        result = run_mock(json.loads(args.config.read_text()), args.steps, args.loopback, args.task, args.mock_output)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"启动失败：{exc}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
