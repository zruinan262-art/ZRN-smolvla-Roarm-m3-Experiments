"""标准库验收。真实设备与模型仅做拒绝路径和替身测试。"""
from dataclasses import replace
import errno
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import time
import unittest
from unittest.mock import MagicMock, Mock, patch

from app.__main__ import run_mock
from app.configuration import prepare_real
from app.control import ActionAdapter, Calibration, Controller, SafetyController, SafetyError
from app.data import DatasetAdapter, DatasetRecorder
from app.hardware import ArmPort, DeviceError, MockRobot, RoArmRobot
from app.observation import Frame, Observation
from app.policy import MockPolicy, PI0PolicyAdapter, PolicyUnavailable
from app.transport import MemoryLoopback, PolicyClient, PolicyServer, PolicyService, TransportError

TASK = "先抓取蓝色方块，再放进左侧托盘。"
IMAGE = "observation.images.synthetic"


def sample(width=6, session="session", seq=0, timestamp=None):
    return Observation((0.0,) * width, {IMAGE: Frame(1, 1, b"\x00\x7f\xff")}, TASK,
                       time.time() if timestamp is None else timestamp, session, seq)


def controller(arms=("left",), policy=None):
    robot = MockRobot(arms)
    robot.connect()
    width = robot.width
    cal = Calibration((-1.0,) * width, (1.0,) * width, (0.1,) * width,
                      (1.0,) * width, (0.0,) * width, True)
    unit = Controller(robot, policy or MockPolicy(width), SafetyController(ActionAdapter(arms, cal), False, 1))
    unit.reset("session")
    return unit


class ControlTests(unittest.TestCase):
    def test_single_mock(self):
        result = run_mock(json.loads(Path("config/mock.json").read_text()), 3, None, TASK)
        self.assertEqual((result["dimension"], result["steps"], result["source"]), (6, 3, "mock"))

    def test_dual_mock(self):
        result = run_mock(json.loads(Path("config/mock_dual.json").read_text()), 3, "memory", TASK)
        self.assertEqual(result["dimension"], 12)
        self.assertEqual(result["last"], {"left": (0.03,) * 6, "right": (-0.03,) * 6})

    def test_dual_split_distinct_indices(self):
        unit = controller(("left", "right"))
        targets = unit.safety.adapter.split(tuple(range(12)))
        self.assertEqual(targets, {"left": tuple(range(6)), "right": tuple(range(6, 12))})

    def test_observation_errors(self):
        obs = sample()
        for invalid in (replace(obs, state=(0,) * 12), replace(obs, task="  "),
                        replace(obs, images={IMAGE: Frame(1, 1, b"\x00")}),
                        replace(obs, images={IMAGE: Frame(1, 1, [0, 0, 0])}),
                        replace(obs, images={"camera": Frame(1, 1, bytes(3))})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                invalid.validate(6)

    def _reject(self, **fields):
        unit = controller()
        base = unit.policy.predict
        unit.policy.predict = lambda o: replace(base(o), **fields)
        with self.assertRaises(SafetyError):
            unit.step(sample())
        self.assertTrue(unit.safety.stopped)
        self.assertFalse(unit.robot.history)

    def test_action_shape(self):
        self._reject(values=(0,) * 32)

    def test_nan_and_inf(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self._reject(values=(value,) * 6)

    def test_limits(self):
        self._reject(values=(2.0,) * 6)

    def test_delta(self):
        self._reject(values=(0.5,) * 6)

    def test_unknown_unit(self):
        self._reject(unit="radian")

    def test_wrong_semantics(self):
        self._reject(semantics="normalized")

    def test_uncalibrated_real(self):
        real = RoArmRobot({"left": ArmPort(None, None, None, None, None)})
        unit = Controller(real, MockPolicy(6), SafetyController(None, True, 1))
        unit.reset("session")
        with self.assertRaises(SafetyError):
            unit.unlock_real("UNLOCK REAL")
        with self.assertRaises(SafetyError):
            unit.step(sample())
        with self.assertRaises(DeviceError):
            real.send({"left": (0,) * 6})
        self.assertEqual(real.devices, {})

    def test_real_gate_with_injected_device_double(self):
        # 直接注入 SDK 替身，验证真实适配器的许可路径，不调用 SDK 构造器。
        fake = Mock()
        fake.joints_angle_get.return_value = [0] * 6
        real = RoArmRobot({"left": ArmPort("test-only", 1, "follower", 1, 1)})
        real.devices["left"] = fake
        cal = Calibration((-10,) * 6, (10,) * 6, (2,) * 6, (1,) * 6, (0,) * 6, True)
        pol = MockPolicy(6)
        native_mock = pol.predict
        pol.predict = lambda obs: replace(native_mock(obs), source="pi0", unit="degree", values=(1,) * 6)
        unit = Controller(real, pol, SafetyController(ActionAdapter(real.arms, cal), True, 1))
        unit.reset("session")
        with self.assertRaises(SafetyError):
            unit.unlock_real("invalid")
        fake.joints_angle_ctrl.assert_not_called()
        unit.unlock_real("UNLOCK REAL")
        unit.step(sample())
        fake.joints_angle_ctrl.assert_called_once_with(angles=[1.0] * 6, speed=1, acc=1)
        with self.assertRaises(DeviceError):
            real.send({"left": (1.0,) * 6})
        unit.stop()
        self.assertFalse(unit.safety.unlocked)

    def test_bad_real_template(self):
        with self.assertRaises(ValueError):
            prepare_real(json.loads(Path("config/dual_arm.json").read_text()))

    def test_estop_and_reset(self):
        unit = controller()
        unit.step(sample())
        unit.stop()
        with self.assertRaises(SafetyError):
            unit.step(sample(seq=1))
        self.assertEqual(len(unit.robot.history), 1)
        unit.reset("next")
        unit.step(sample(session="next"))
        self.assertEqual(len(unit.robot.history), 2)

    def test_estop_during_policy(self):
        unit = controller()
        entered, release = Event(), Event()
        original = unit.policy.predict
        def delayed(obs):
            entered.set()
            if not release.wait(1):
                raise TimeoutError("测试未及时释放推理")
            return original(obs)
        unit.policy.predict = delayed
        errors = []
        def attempt():
            try:
                unit.step(sample())
            except SafetyError as exc:
                errors.append(exc)
        worker = Thread(target=attempt)
        worker.start()
        try:
            self.assertTrue(entered.wait(1))
            unit.stop()
        finally:
            release.set()
            worker.join(1)
        self.assertEqual(len(errors), 1)
        self.assertFalse(unit.robot.history)

    def test_mock_device_error_latches(self):
        unit = controller()
        unit.robot.fail_next = True
        with self.assertRaises(DeviceError):
            unit.step(sample())
        with self.assertRaises(SafetyError):
            unit.step(sample(seq=1))
        unit.robot.disconnect()
        with self.assertRaises(DeviceError):
            unit.robot.read()

    def test_stale_observation(self):
        unit = controller()
        with self.assertRaisesRegex(SafetyError, "过期"):
            unit.step(sample(timestamp=time.time() - 5))

    def test_action_queue_reset(self):
        unit = controller()
        unit.queue.append(unit.policy.predict(sample()))
        self.assertEqual(len(unit.queue), 1)
        unit.reset("next")
        self.assertEqual(len(unit.queue), 0)
        self.assertEqual(unit.policy.session, "next")

    def test_no_sdk_import_in_mock(self):
        import builtins
        original = builtins.__import__
        def guarded(name, *args, **kwargs):
            if name.startswith(("roarm_sdk", "serial", "cv2", "torch", "lerobot")):
                raise AssertionError(f"MOCK 不应导入 {name}")
            return original(name, *args, **kwargs)
        with patch("builtins.__import__", side_effect=guarded):
            run_mock(json.loads(Path("config/mock.json").read_text()), 2, "memory", TASK)


class TransportTests(unittest.TestCase):
    def make_client(self, factory=lambda: MockPolicy(6), timeout=0.3):
        loop = MemoryLoopback(PolicyService(factory, 6))
        cli = PolicyClient(0, 6, timeout, loopback=loop)
        cli.reset("session")
        self.addCleanup(loop.close)
        return cli, loop

    def test_json_round_trip_full_task_and_sessions(self):
        cli, loop = self.make_client()
        cli2 = PolicyClient(0, 6, loopback=loop)
        cli2.reset("other")
        action = cli.predict(sample())
        cli2.predict(replace(sample(session="other"), task="另一个会话"))
        self.assertEqual(action.values, (0.01,) * 6)
        self.assertEqual(loop.service.sessions["session"][0].last_task, TASK)
        self.assertEqual(loop.service.sessions["other"][0].last_task, "另一个会话")
        with self.assertRaises(TransportError):
            cli.predict(sample(session="other"))
        cli.reset("third")
        self.assertNotIn("session", loop.service.sessions)
        self.assertEqual(cli.predict(sample(session="third")).seq, 0)

    def test_server_error_response(self):
        cli, _ = self.make_client()
        cli.predict(sample())
        with self.assertRaisesRegex(TransportError, "重放"):
            cli.predict(sample())

    def test_timeout_stops_controller(self):
        release = Event()
        self.addCleanup(release.set)
        model = MockPolicy(6)
        original = model.predict
        def delayed(obs):
            release.wait(0.5)
            return original(obs)
        model.predict = delayed
        cli, _ = self.make_client(lambda: model, 0.05)
        unit = controller(policy=cli)
        with self.assertRaisesRegex(SafetyError, "超时"):
            unit.step(sample())
        self.assertFalse(unit.robot.history)

    def test_disconnect(self):
        cli, loop = self.make_client()
        loop.close()
        with self.assertRaisesRegex(TransportError, "断开"):
            cli.predict(sample())

    def test_expired_response(self):
        model = MockPolicy(6, ttl=0.01)
        cli, _ = self.make_client(lambda: model)
        with self.assertRaisesRegex(TransportError, "过期"):
            cli.predict(sample(timestamp=time.time() - 0.1))

    def test_real_tcp_loopback_if_allowed(self):
        import socket
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                probe.bind(("127.0.0.1", 0))
        except OSError as exc:
            if exc.errno in (errno.EPERM, errno.EACCES):
                self.skipTest(f"当前运行沙箱禁止 IPv4 socket：{exc}")
            raise

        for width in (6, 12):
            with self.subTest(width=width):
                release = Event()
                class SlowPolicy(MockPolicy):
                    def predict(self, obs):
                        if obs.task == "timeout":
                            release.wait(0.5)
                        return super().predict(obs)
                with PolicyServer(lambda: SlowPolicy(width), width).start() as server:
                    host, port = server.server_address
                    self.assertEqual(host, "127.0.0.1")
                    cli = PolicyClient(port, width, timeout=0.15)
                    cli.reset("session")
                    obs = sample(width)
                    values = cli.predict(obs).values
                    self.assertEqual(values, (0.01,) * 6 + (-0.01,) * (width - 6))
                    with self.assertRaisesRegex(TransportError, "重放"):
                        cli.predict(obs)
                    try:
                        with self.assertRaises(TransportError):
                            cli.predict(replace(sample(width, seq=1), task="timeout"))
                    finally:
                        release.set()
                    cli.close()
                    with socket.create_connection((host, port), timeout=0.5) as incomplete:
                        incomplete.sendall(b"\x00")
                    # 客户端提前关闭后，服务仍可完成下一会话。
                    cli.reset("replacement")
                    self.assertEqual(cli.predict(sample(width, session="replacement")).seq, 0)
                    cli.close()
                with self.assertRaises(TransportError):
                    cli.reset("closed")



class AdapterTests(unittest.TestCase):
    def test_missing_real_model_dependencies(self):
        policy = PI0PolicyAdapter(Path("/unused"), None, 6)
        policy.reset("session")
        with patch("app.policy.importlib.util.find_spec", return_value=None):
            with self.assertRaisesRegex(PolicyUnavailable, "缺少依赖.*torch"):
                policy.predict(sample())

    def test_pi0_batch_full_task_with_stub(self):
        policy = PI0PolicyAdapter(Path("/unused"), None, 6, unit="degree", semantics="absolute_joint")
        policy.model = Mock()
        policy.model.config.tokenizer_max_length = 48
        policy.model.language_tokenizer.return_value = {"input_ids": [2, 99, 108]}
        policy.torch = MagicMock()
        policy.image_keys = {IMAGE}
        output = policy.model.select_action.return_value
        output.shape = (1, 6)
        output.__getitem__ = Mock(return_value=Mock())
        output[0].detach().cpu().tolist.return_value = [1.0] * 6
        policy.reset("session")
        result = policy.predict(sample())
        batch = policy.model.select_action.call_args.args[0]
        self.assertEqual(batch["task"], [TASK])
        self.assertEqual((result.values, result.source), ((1.0,) * 6, "pi0"))
        self.assertEqual(policy.model.reset.call_count, 2)
        policy.model.select_action.reset_mock()
        policy.model.language_tokenizer.return_value = {"input_ids": [2] * 49}
        with self.assertRaisesRegex(ValueError, "49 token.*48"):
            policy.predict(sample())
        policy.model.select_action.assert_not_called()

    def test_mock_capture_export_has_explicit_provenance(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "mock.jsonl"
            run_mock(json.loads(Path("config/mock.json").read_text()), 3, None, TASK, path)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual([r["seq"] for r in rows], [0, 1, 2])
            self.assertTrue(all(r["format"] == "project-mock-jsonl-v1" and r["source"] == "mock" for r in rows))

    def test_mock_refused_by_official_dataset_adapter(self):
        recorder = DatasetRecorder(6)
        policy = MockPolicy(6)
        policy.reset("session")
        obs = sample()
        recorder.append(obs, policy.predict(obs))
        data = Mock()
        with self.assertRaisesRegex(ValueError, "遥操作"):
            DatasetAdapter(data, 6).write_episode(recorder)
        data.add_frame.assert_not_called()


if __name__ == "__main__":
    unittest.main()
