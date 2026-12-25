"""Integration regression independent of historical run files."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
import mechanics
from evaluate import evaluate

HERE = Path(__file__).resolve().parent


class AllPolicy(mechanics.Sim):
    def step(self, target, stage, grip=False, vmax=1.):
        super().step(target, 'POLICY', grip, vmax)


class NoPhase(mechanics.Sim):
    def step(self, target, stage, grip=False, vmax=1.):
        super().step(target, None, grip, vmax)


class Invariance(unittest.TestCase):
    def test_identical_integration(self):
        """A stage rename must preserve every integration tick and substep."""
        import os
        from run import MESHES
        config = json.loads((HERE / 'config.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            solver = Path(directory) / 'contact.so'
            subprocess.run(['g++', '-O3', '-fPIC', '-shared', '-I/usr/include/bullet',
                            str(HERE/'contact.cpp'), '-o', str(solver),
                            '-lBulletDynamics', '-lBulletCollision', '-lLinearMath'], check=True)
            mechanics.configure(config, Path(os.getenv('GRASP_MESHES', MESHES)), solver)
            reference = None
            for cls in (mechanics.Sim, AllPolicy, NoPhase):
                sim = cls('test', **config['settings'])
                sim.pick(True)
                trace = dict(a=np.asarray(sim.log), y=np.asarray(sim.control),
                             init=sim.initial, sub=np.asarray(sim.sub), drive=np.asarray(sim.drive))
                self.assertTrue(evaluate(trace)['placed'])
                self.assertGreater(len(trace['sub']), 0)
                if reference is None:
                    reference = trace
                else:
                    for key in trace:
                        np.testing.assert_array_equal(reference[key], trace[key])
                del sim


if __name__ == '__main__':
    unittest.main()
