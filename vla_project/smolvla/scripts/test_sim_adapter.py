import unittest

import numpy as np

from sim_adapter import ActionAdapter, observation
from sim_camera import render


class SimAdapterTests(unittest.TestCase):
    def setUp(self):
        self.gate = ActionAdapter()
        self.raw = np.zeros((1, 50, 6))
        self.home = np.array([0, 0, 1.5708, 0, 0, 0])

    def test_all_finite_models_are_blocked(self):
        self.assertEqual(self.gate.screen(self.raw, self.gate.epoch, 1, 30), "MAPPING_NOT_VERIFIED")

    def test_bad_action_shapes_and_values(self):
        for bad in (self.raw[0], self.raw + np.nan, self.raw + np.inf):
            self.assertEqual(self.gate.screen(bad, self.gate.epoch, 1, 30), "INVALID_ACTION")

    def test_deadline_boundary(self):
        self.assertEqual(self.gate.screen(self.raw, self.gate.epoch, 29.99, 30), "MAPPING_NOT_VERIFIED")
        for elapsed in (30, 31, -1, np.nan):
            self.assertEqual(self.gate.screen(self.raw, self.gate.epoch, elapsed, 30), "DEADLINE_EXCEEDED")

    def test_stop_and_reset(self):
        active = self.gate.epoch
        self.gate.stop()
        self.assertEqual(self.gate.screen(self.raw, active, 1, 30), "STOPPED")
        self.gate.reset()
        self.assertEqual(self.gate.screen(self.raw, active, 1, 30), "STALE_EPOCH")
        self.assertEqual(self.gate.screen(self.raw, self.gate.epoch, 1, 30), "MAPPING_NOT_VERIFIED")

    def test_synthetic_robot_limits(self):
        for shift, expected in [(0, "COLLISION_CHECK_UNAVAILABLE"), (.05, "COLLISION_CHECK_UNAVAILABLE"),
                                (.051, "STEP_LIMIT"), (3.1416, "STEP_LIMIT"), (3.14161, "JOINT_LIMIT")]:
            target = self.home.copy()
            target[0] += shift
            self.assertEqual(self.gate.inspect_robot_units(self.home, target), expected)
        self.assertEqual(self.gate.inspect_robot_units(self.home, self.home - 0.001), "JOINT_LIMIT")

    def test_distinct_rgb_frames_and_synchronized_observation(self):
        front, wrist = [np.asarray(render(camera)) for camera in ("front", "wrist")]
        self.assertFalse(np.array_equal(front, wrist))
        batch = observation((8, front), (8, wrist), (8, self.home), "task")
        self.assertEqual(batch["observation.images.front"].shape, (3, 480, 640))
        self.assertEqual(batch["observation.images.front"].dtype, np.float32)
        self.assertLessEqual(batch["observation.images.front"].max(), 1)
        with self.assertRaisesRegex(ValueError, "unsynchronized"):
            observation((8, front), (9, wrist), (8, self.home), "task")
        with self.assertRaisesRegex(ValueError, "RGB"):
            observation((8, front[:, :, 0]), (8, wrist), (8, self.home), "task")


if __name__ == "__main__":
    unittest.main()
