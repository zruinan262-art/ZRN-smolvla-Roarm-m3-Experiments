import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import time
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch
from dataclasses import replace

from app.checkpoint import sha256, verify_statistics
from app.control import ActionAdapter, Calibration, Controller, SafetyController, SafetyError
from app.data import DatasetAdapter, EpisodeCapture
from app.hardware import DeviceError, MockRobot
from app.observation import Frame, Observation
from app.policy import MockPolicy, PI0PolicyAdapter
from app.teleop import JOINTS, MockLeaderPolicy, ordered_joints
from app.transport import PolicyClient, PolicyServer
from scripts.check_data_quality import check
from scripts.rehearse import run


CAMERA = "observation.images.fixture"


def sample(seq, width=6, task="first"):
    return Observation((0.,) * width, {CAMERA: Frame(8, 8, bytes(8 * 8 * 3))}, task,
                       time.time(), "session", seq)


def setup(policy, robot=None):
    robot = robot or MockRobot(("left",))
    robot.connect()
    w = robot.width
    cal = Calibration((-1.,) * w, (1.,) * w, (.1,) * w, (1.,) * w, (0.,) * w, True)
    controller = Controller(robot, policy, SafetyController(ActionAdapter(robot.arms, cal), False, 1.),
                            period=.01)
    controller.reset("session")
    return controller


class IntegrationTests(TestCase):
    def test_pi0_adapter_drains_one_official_queue_with_a_double(self):
        policy = PI0PolicyAdapter(Path("."), None, 6, unit="degree", semantics="absolute_joint")
        policy.model, policy.torch = Mock(), MagicMock()
        policy.image_keys = {CAMERA}
        policy.model.config.n_action_steps = 3
        policy.model.config.tokenizer_max_length = 48
        policy.model.language_tokenizer.return_value = {"input_ids": [2, 99, 108]}
        output = []
        for index in range(3):
            tensor = MagicMock(shape=(1, 6))
            tensor[0].detach().cpu().tolist.return_value = [float(index)] * 6
            output.append(tensor)
        policy.model.select_action.side_effect = output
        policy.reset("session")
        chunk = policy.predict_chunk(sample(0))
        self.assertEqual([action.values[0] for action in chunk.actions], [0., 1., 2.])
        self.assertEqual(policy.model.select_action.call_count, 3)
        self.assertEqual(policy.model.reset.call_count, 2)  # 会话初始化和 chunk，各一次

    def test_queue_expiry_replay_and_invalid_action_latch(self):
        for problem in ("expiry", "replay", "invalid"):
            with self.subTest(problem=problem):
                class Broken(MockPolicy):
                    def predict_chunk(self, obs):
                        chunk = super().predict_chunk(obs)
                        if problem == "invalid":
                            chunk = replace(chunk, actions=(replace(chunk.actions[0], unit="degree"),))
                        if problem == "expiry":
                            chunk = replace(chunk, actions=tuple(replace(row, ttl=.001)
                                                                  for row in chunk.actions))
                        return chunk

                controller = setup(Broken(6))
                if problem == "expiry":
                    old = replace(sample(0), timestamp=time.time() - .02)
                    with self.assertRaises(SafetyError):
                        controller.step(old, continuous=True)
                elif problem == "replay":
                    before = sample(0)
                    controller.step(before, continuous=True)
                    with self.assertRaises(SafetyError):
                        controller.step(before, continuous=True)
                else:
                    with self.assertRaises(SafetyError):
                        controller.step(sample(0), continuous=True)
                self.assertEqual(len(controller.robot.history), int(problem == "replay"))
                self.assertTrue(controller.safety.stopped)
                self.assertEqual(len(controller.queue), 0)

    def test_day02_mock_task_switch_replaces_pending_chunk(self):
        with PolicyServer(lambda: MockPolicy(6), 6).start() as server:
            policy = PolicyClient(server.server_address[1], 6)
            controller = setup(policy)
            controller.step(sample(0), continuous=True)
            self.assertEqual(len(controller.queue), 2)
            old_chunk = controller.last_chunk["chunk_id"]
            time.sleep(controller.period + 0.01)
            controller.step(sample(1, task="second"), continuous=True)
            self.assertNotEqual(controller.last_chunk["chunk_id"], old_chunk)
            self.assertEqual(controller.last_chunk["task"], "second")
            self.assertEqual(controller.last_chunk["action_index"], 0)
            self.assertEqual(len(controller.queue), 2)
            policy.close()

    def test_stop_while_remote_work_is_pending(self):
        entered, release, errors = Event(), Event(), []

        class Delayed(MockPolicy):
            def predict_chunk(self, obs):
                entered.set()
                release.wait(1)
                return super().predict_chunk(obs)

        controller = setup(Delayed(6))

        def step():
            try:
                controller.step(sample(0), continuous=True)
            except SafetyError as error:
                errors.append(error)

        worker = Thread(target=step)
        worker.start()
        try:
            self.assertTrue(entered.wait(1))
            controller.stop()
        finally:
            release.set()
            worker.join(2)
        self.assertTrue(errors)
        self.assertEqual(controller.state, "STOPPED")
        self.assertFalse(controller.robot.history)

    def test_queue_health_stops_on_tcp_disconnect(self):
        with PolicyServer(lambda: MockPolicy(6), 6).start() as server:
            controller = setup(PolicyClient(server.server_address[1], 6, timeout=.15))
            controller.step(sample(0), continuous=True)
        time.sleep(.02)
        with self.assertRaises(SafetyError):
            controller.step(sample(1), continuous=True)
        self.assertEqual(len(controller.robot.history), 1)
        self.assertEqual(len(controller.queue), 0)

    def test_timeout_and_repeated_chunk_id_reject(self):
        class Slow(MockPolicy):
            def predict_chunk(self, obs):
                time.sleep(.12)
                return super().predict_chunk(obs)

        with PolicyServer(lambda: Slow(6), 6).start() as server:
            controller = setup(PolicyClient(server.server_address[1], 6, timeout=.04))
            with self.assertRaises(SafetyError):
                controller.step(sample(0), continuous=True)
            self.assertFalse(controller.robot.history)

        class StaleId(MockPolicy):
            def predict_chunk(self, obs):
                return replace(super().predict_chunk(obs), chunk_id="session:0")

        controller = setup(StaleId(6))
        with self.assertRaises(SafetyError):
            controller.step(sample(1), continuous=True)
        self.assertFalse(controller.robot.history)

    def test_dual_partial_send_fault_is_latched(self):
        class Partial(MockRobot):
            def send(self, targets):
                self.history.append({"left": targets["left"]})
                raise DeviceError("fixture right disconnected after left")

        robot = Partial(("left", "right"))
        controller = setup(MockPolicy(12), robot)
        with self.assertRaises(DeviceError):
            controller.step(sample(0, 12), continuous=True)
        with self.assertRaises(SafetyError):
            controller.step(sample(1, 12), continuous=True)
        self.assertEqual(len(robot.history), 1)
        self.assertEqual(set(robot.history[0]), {"left"})
        self.assertEqual(len(controller.queue), 0)

    def test_named_leader_and_input_failures(self):
        self.assertEqual(ordered_joints(JOINTS[::-1], list(range(5, -1, -1)), "degree"), tuple(range(6)))
        self.assertAlmostEqual(ordered_joints(JOINTS, [math.pi] * 6, "radian")[0], 180)
        for source in (lambda: (JOINTS[:-1] + (JOINTS[0],), [0] * 6, "degree"),
                       lambda: (JOINTS, [0] * 5, "degree"),
                       lambda: (JOINTS, [0] * 6, "bad"),
                       lambda: (JOINTS, [0] * 6, "radian"),
                       ):
            controller = setup(MockLeaderPolicy(source))
            obs = replace(sample(0), images={CAMERA: Frame(8, 8, b"")}) if source()[-1] == "radian" else sample(0)
            with self.assertRaises(SafetyError):
                controller.step(obs)
            self.assertFalse(controller.robot.history)
        for value in (float("nan"), .9):
            controller = setup(MockLeaderPolicy(lambda: (JOINTS, [value] * 6, "degree")))
            with self.assertRaises(SafetyError):
                controller.step(sample(0))
            self.assertFalse(controller.robot.history)
        def disconnected():
            raise DeviceError("Leader 未连接")
        controller = setup(MockLeaderPolicy(disconnected))
        with self.assertRaises(DeviceError):
            controller.step(sample(0))
        self.assertFalse(controller.robot.history)

    def test_recording_failure_ends_rehearsal(self):
        with TemporaryDirectory() as name:
            folder = Path(name) / "fault"
            with patch("scripts.rehearse.DatasetRecorder.append", side_effect=OSError("fixture log failure")):
                with self.assertRaises(OSError):
                    run(6, "chunk", folder)
            self.assertFalse((folder / "report.json").exists())
            self.assertFalse((folder / "capture.jsonl").exists())

    def test_episode_save_discard_and_quality(self):
        with TemporaryDirectory() as name:
            root = Path(name) / "SYNTHETIC_TEST_capture"
            adapter = DatasetAdapter.create(root, "local/SYNTHETIC_TEST", 6, 10, {CAMERA: (8, 8)}, False)
            self.assertEqual(adapter.dataset.features["action"]["names"], list(JOINTS))
            (root / "SYNTHETIC_TEST.json").touch()
            for success in (False, True):
                capture = EpisodeCapture(adapter, source="SYNTHETIC", calibration_id="fixture", device_id="mock")
                capture.start()
                stamp = time.time()
                for i in range(3):
                    obs = replace(sample(i), timestamp=stamp + i / 10)
                    from app.control import Action
                    capture.append(obs, Action((i / 100,) * 6, "teleop", "degree", "absolute_joint",
                                               obs.session, obs.seq, obs.timestamp, .5),
                                   sample_monotonic_ns=i * 100_000_000)
                capture.finish(success, "" if success else "fixture failed")
            report = check(root, "local/SYNTHETIC_TEST", 6)
            self.assertEqual(report["episodes"], {0: 3})
            self.assertEqual(report["source"], "SYNTHETIC")
            self.assertEqual(report["timing_sidecars"], 1)
            states = [json.loads(line)["state"] for line in (root / "capture_attempts.jsonl").read_text().splitlines()]
            self.assertEqual(states, ["DISCARDED", "SAVED"])

    def test_training_stats_origin_missing_and_tiny_std(self):
        with self.assertRaisesRegex(ValueError, "缺少"):
            verify_statistics({}, 6)
        with TemporaryDirectory() as name:
            path = Path(name) / "stats.json"
            record = {"source": "real_teleop", "dataset_version": "fixture", "calibration_id": "fixture",
                      "joint_names": list(JOINTS), "features": {
                          key: {"mean": [0] * 6, "std": [1] * 6}
                          for key in ("observation.state", "action")}}
            binding = {"stats_file": str(path), "stats_source": "fixture", "calibration_id": "fixture",
                       "joint_names": list(JOINTS)}
            path.write_text(json.dumps(record))
            binding["stats_sha256"] = sha256(path)
            self.assertEqual(set(verify_statistics(binding, 6)), {"observation.state", "action"})
            record["features"]["action"]["std"][1] = 1e-9
            path.write_text(json.dumps(record))
            binding["stats_sha256"] = sha256(path)
            with self.assertRaisesRegex(ValueError, "标准差过小"):
                verify_statistics(binding, 6)
