import unittest

import numpy as np

from recovery_safety import RecoverySafety, swept_sphere_collision


class RecoverySafetyTests(unittest.TestCase):
    def setUp(self):
        self.gate = RecoverySafety()
        self.home = np.array([0, 0, 1.5708, 0, 0, 0])
        target = self.home.copy()
        target[0] = 0.04
        self.path = np.array([self.home, target])
        self.config = dict(segment_seconds=[1], epoch=self.gate.epoch, observation_time=1,
                           inference_start=1.1, now=1.2, freshness_limit=.5, timeout=.4,
                           velocity_limits=[.1] * 6, max_step=.05)

    def review(self, **overrides):
        return self.gate.review(self.path, **(self.config | overrides))

    def test_limits_and_invalid_input(self):
        self.assertEqual(self.review(max_step=.03), "STEP_LIMIT")
        self.assertEqual(self.review(segment_seconds=[.1]), "VELOCITY_LIMIT")
        self.assertEqual(self.review(segment_seconds=[0]), "INVALID_PATH")
        self.path[1, 5] = -.001
        self.assertEqual(self.review(), "JOINT_LIMIT")
        self.path[1, 5] = np.nan
        self.assertEqual(self.review(), "INVALID_PATH")

    def test_stop_reset_observation_and_timeout(self):
        self.assertEqual(self.review(now=1.6), "DEADLINE_EXCEEDED")
        self.assertEqual(self.review(now=1.5, timeout=1), "STALE_OBSERVATION")
        self.assertEqual(self.review(observation_time=2), "INVALID_TIMESTAMP")
        self.gate.stop()
        self.assertEqual(self.review(), "STOPPED")
        self.gate.reset()
        self.assertEqual(self.review(), "STALE_EPOCH")

    def test_unknown_checker_fails_closed(self):
        self.assertEqual(self.review(), "COLLISION_CHECK_UNAVAILABLE")
        self.assertEqual(self.review(collision_checks=(lambda *_: False, lambda *_: None)),
                         "COLLISION_CHECK_UNAVAILABLE")

    def test_self_contact_between_clear_endpoints(self):
        def check(left, right):
            a = [left[0], 0, 0]
            b = [right[0], 0, 0]
            return swept_sphere_collision(a, b, b, a, .005)
        self.assertEqual(self.review(collision_checks=(check, lambda *_: False)), "SELF_COLLISION")

    def test_environment_contact_between_clear_endpoints(self):
        def check(left, right):
            center = [.02, 0, 0]
            return swept_sphere_collision([left[0], 0, 0], [right[0], 0, 0], center, center, .005)
        self.assertFalse(swept_sphere_collision([0, 0, 0], [0, 0, 0], [.02, 0, 0], [.02, 0, 0], .005))
        self.assertFalse(swept_sphere_collision([.04, 0, 0], [.04, 0, 0], [.02, 0, 0], [.02, 0, 0], .005))
        self.assertEqual(self.review(collision_checks=(lambda *_: False, check)), "ENVIRONMENT_COLLISION")

    def test_clear_fixture_never_unlocks_mapping(self):
        self.assertEqual(self.review(collision_checks=(lambda *_: False, lambda *_: False)),
                         "MAPPING_NOT_VERIFIED")

    def test_every_segment_reviewed(self):
        self.path = np.vstack([self.path, self.home])
        seen = []
        def check(left, right):
            seen.append((left[0], right[0]))
            return False
        result = self.review(segment_seconds=[1, 1], collision_checks=(check, lambda *_: False))
        self.assertEqual(result, "MAPPING_NOT_VERIFIED")
        self.assertEqual(seen, [(0, .04), (.04, 0)])


if __name__ == "__main__":
    unittest.main()
