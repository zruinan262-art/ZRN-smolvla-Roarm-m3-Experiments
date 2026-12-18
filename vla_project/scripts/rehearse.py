"""硬件到货前演练，只构造 MOCK 相机、机械臂和本机服务。"""
import argparse
from contextlib import ExitStack
from dataclasses import replace
import json
from pathlib import Path
from statistics import mean, median
import math
import time
from uuid import uuid4

from app.control import ActionAdapter, Calibration, Controller, SafetyController
from app.data import DatasetRecorder
from app.hardware import MockCamera, MockRobot
from app.observation import capture
from app.policy import MockPolicy
from app.teleop import JOINTS, MockLeaderPolicy
from app.transport import PolicyClient, PolicyServer


def summarize(samples):
    return {"mean": mean(samples), "median": median(samples),
            "p95": sorted(samples)[math.ceil(len(samples) * .95) - 1]}


def run(width, mode, folder: Path, period: float = .04):
    robot = MockRobot(("left",) if width == 6 else ("left", "right"))
    camera = MockCamera()
    cal = Calibration((-1.,) * width, (1.,) * width, (.1,) * width,
                      (1.,) * width, (0.,) * width, True)
    clock = time.monotonic
    with ExitStack() as stack:
        robot.connect()
        camera.connect()
        stack.callback(robot.disconnect)
        stack.callback(camera.disconnect)
        if mode == "chunk":
            server = stack.enter_context(PolicyServer(lambda: MockPolicy(width), width).start())
            policy = PolicyClient(server.server_address[1], width)
            stack.callback(policy.close)
        else:
            if width != 6:
                raise ValueError("遥操作首轮只演练单臂")
            trajectory = iter(tuple(math.radians((step + axis) / 100) for axis in reversed(range(6)))
                              for step in range(1, 10))
            policy = MockLeaderPolicy(lambda: (JOINTS[::-1], next(trajectory), "radian"))
        controller = Controller(robot, policy, SafetyController(ActionAdapter(robot.arms, cal), False, 1.0),
                                period=period)
        session = uuid4().hex
        controller.reset(session)
        recorder = DatasetRecorder(width, capacity=9)
        timings, chunks, checks = [], [], []
        folder.mkdir(parents=True)
        with (folder / "cycles.jsonl").open("x") as log:
            try:
                for seq in range(9):
                    if seq:
                        time.sleep(period)
                    start = clock()
                    task = "抓取红色积木并放入托盘。" if seq < 7 else "Return to the starting pose."
                    obs = capture(robot, {"a": camera}, {"observation.images.mock": "a"},
                                  task, time.time(), session, seq)
                    action = controller.step(obs, continuous=mode == "chunk")
                    # MOCK 控制周期记录关联当前采样，另列原 chunk 锚点。
                    recorder.append(obs, replace(action, seq=obs.seq, timestamp=obs.timestamp))
                    timings.append((clock() - start) * 1000)
                    chunks.append(controller.last_chunk)
                    feedback = robot.read()
                    if feedback != tuple(action.values):
                        raise ValueError("MOCK 反馈与批准动作不匹配")
                    checks.append(seq)
                    log.write(json.dumps({"source": "MOCK", "task": task, "seq": seq,
                                          "chunk": controller.last_chunk, "ms": timings[-1],
                                          "targets": robot.history[-1], "feedback": feedback},
                                         ensure_ascii=False) + "\n")
                recorder.write_mock(folder / "capture.jsonl")
            finally:
                controller.stop()
        consumed = [(entry["chunk_id"], entry["action_index"]) for entry in chunks if entry]
        report = {"source": "MOCK", "mode": mode, "width": width, "cycles": len(checks),
                  "actions": len(robot.history), "chunks": len({item[0] for item in consumed}),
                  "duplicate_executions": len(consumed) - len(set(consumed)), "stop": controller.state,
                  "period_seconds": period, "cycle_ms": summarize(timings)}
        (folder / "report.json").write_text(json.dumps(report, indent=2))
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width", type=int, choices=(6, 12), default=6)
    parser.add_argument("--mode", choices=("chunk", "teleop"), default="chunk")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.width, args.mode, args.output)))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(2, f"演练停止：{exc}\n")


if __name__ == "__main__":
    main()
