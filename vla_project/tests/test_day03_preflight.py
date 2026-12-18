"""到货前契约测试，夹具不带真实校准或训练统计。"""
from dataclasses import replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from app.checkpoint import sha256, verify_statistics
from app.configuration import prepare_real
from app.control import Action, ActionAdapter, Calibration
from app.data import DatasetRecorder
from app.observation import Frame, Observation
from app.teleop import JOINTS, ordered_joints
from scripts.train_one_step import build_command


class Day03Preflight(TestCase):
    def test_six_twelve_mapping_round_trip_and_width_rejection(self):
        for arms in (("left",), ("left", "right")):
            with self.subTest(arms=arms):
                width = 6 * len(arms)
                signs = (-1., 1.) * (width // 2)
                offsets = tuple(float(i) for i in range(width))
                cal = Calibration((-90.,) * width, (90.,) * width, (5.,) * width, signs, offsets, True)
                adapter = ActionAdapter(arms, cal)
                state = tuple(float(i) + 2 for i in range(width))
                model = adapter.state_to_model(state)
                self.assertEqual(adapter.convert(model), state)
                self.assertEqual(tuple(x for part in adapter.split(state).values() for x in part), state)
                self.assertEqual(tuple(adapter.split(state)), arms)
                with self.assertRaises(ValueError):
                    adapter.convert((0.,) * 32)
        rad = tuple(math.radians(n) for n in reversed(range(6)))
        for degree, expected in zip(ordered_joints(JOINTS[::-1], rad, "radian"), range(6)):
            self.assertAlmostEqual(degree, expected)

    def test_recording_rejects_bad_alignment_and_duplicate_clock(self):
        obs = Observation((0.,) * 6, {"observation.images.fixture": Frame(1, 1, bytes(3))},
                          "fixture", 1., "day03-fixture", 0)
        action = Action((0.,) * 6, "mock", "mock_unit", "absolute_joint", obs.session,
                        obs.seq, obs.timestamp, .5)
        recorder = DatasetRecorder(6)
        with self.assertRaisesRegex(ValueError, "标识"):
            recorder.append(obs, replace(action, seq=1), sample_monotonic_ns=1)
        recorder.append(obs, action, sample_monotonic_ns=1)
        with self.assertRaisesRegex(ValueError, "递增"):
            recorder.append(replace(obs, seq=1), replace(action, seq=1), sample_monotonic_ns=1)
        self.assertEqual(len(recorder.frames), 1)

    def test_templates_stay_locked_and_synthetic_stats_are_rejected(self):
        for path in (Path("config/single_arm.json"), Path("config/dual_arm.json")):
            with self.assertRaisesRegex(ValueError, "待核实"):
                prepare_real(json.loads(path.read_text()))
        config = json.loads(Path("config/cloud_pi0.json").read_text())
        with self.assertRaisesRegex(ValueError, "checkpoint 和数据集"):
            build_command(config, Path("outputs/unused-day03"))
        with TemporaryDirectory() as root:
            stats = Path(root) / "synthetic.json"
            stats.write_text(json.dumps({"source": "SYNTHETIC", "dataset_version": "fixture",
                                        "calibration_id": "fixture", "joint_names": list(JOINTS)}))
            with self.assertRaisesRegex(ValueError, "来源"):
                verify_statistics({"stats_file": str(stats), "stats_sha256": sha256(stats),
                                   "calibration_id": "fixture", "stats_source": "fixture",
                                   "joint_names": list(JOINTS)}, 6)
