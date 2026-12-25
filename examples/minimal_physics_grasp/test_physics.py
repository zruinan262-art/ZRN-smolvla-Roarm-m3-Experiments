"""Test evaluator semantics with isolated fault injections, never counted as trials."""
import os
from pathlib import Path
import unittest

import numpy as np

from evaluate import evaluate


class PhysicsTests(unittest.TestCase):
    def setUp(self):
        with np.load(Path(os.getenv('GRASP_OUTPUT', 'grasp-output'))/'trace.npz') as trace:
            self.trace = dict(trace)
        self.a = self.trace['a']

    def score(self):
        return evaluate(self.trace)

    def test_complete(self):
        self.assertTrue(self.score()['placed'])

    def test_touch(self):
        self.a[:, 12] = 0
        self.a[600, 12] = 32
        self.assertTrue(self.score()['touched'])
        self.assertFalse(self.score()['pick'])

    def test_one_finger(self):
        self.a[:, 12] = self.a[:, 12].astype(int) & 32
        self.assertFalse(self.score()['both'])
        self.assertFalse(self.score()['pick'])

    def test_short(self):
        self.a[1100:, 12] = 0
        self.assertTrue(self.score()['both'])
        self.assertFalse(self.score()['pick'])

    def test_lost_in_transfer(self):
        self.a[1900:, 12] = 0
        self.a[1900:, 51] = 256
        self.a[1900:, 8] = .0225
        self.assertTrue(self.score()['pick'])
        self.assertFalse(self.score()['placed'])

    def test_outside(self):
        self.a[-240:, 6] += .2
        self.assertTrue(self.score()['released'])
        self.assertFalse(self.score()['placed'])

    def test_depth(self):
        self.a[320, 13] = .002
        self.assertIn('penetration', self.score()['veto'])
        self.assertFalse(self.score()['pick'])

    def test_guard(self):
        self.a[500, 63] = 1
        result = evaluate(self.trace, terminated=True)
        self.assertTrue(result['physical_place'])
        self.assertFalse(result['placed'])
        self.assertEqual(result['outcome'], 'safety')

    def test_rename(self):
        baseline = self.score()
        for stage in ['POLICY', 'RELEASE', 'HOLD', 'other']:
            self.trace['stage'] = np.full(len(self.a), stage)
            self.assertEqual(self.score(), baseline)

    def test_no_stage(self):
        self.assertNotIn('stage', self.trace)
        self.assertTrue(self.score()['placed'])

    def test_supported_lift(self):
        self.a[:, 51] = 256
        self.assertFalse(self.score()['lift'])
        self.assertFalse(self.score()['pick'])

    def test_raw_limit(self):
        self.trace['raw'] = np.full((1, 6), 9.)
        self.assertTrue(self.score()['physical_grasp'])
        self.assertFalse(self.score()['pick'])

    def test_unsettled(self):
        self.a[-50:, 9] = .1
        self.assertFalse(self.score()['placed'])

    def test_no_opening(self):
        self.a[2500:, 5] = self.a[2500, 5]
        self.assertFalse(self.score()['released'])


if __name__ == '__main__':
    unittest.main()
