"""Replay simulated policy commands through a fresh solver. No model inference."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parents[1]/'examples/minimal_physics_grasp'
sys.path.insert(0, str(EXAMPLE))
import mechanics
from evaluate import HIGH, LOW, evaluate
from run import MESHES

HZ = 240
TICKS = HZ // 5
DURATION = 24


class Deadline(Exception):
    """Signal the common simulation horizon."""


class Trial(mechanics.Sim):
    def step(self, *args, **kwargs):
        if len(self.log) >= DURATION*HZ:
            raise Deadline
        super().step(*args, **kwargs)

    def distance(self):
        """Oracle TCP distance in mm. Used by the gate, never passed to the policy."""
        wrist = self.matrix(self.q)[5]
        tcp = wrist[:3, 3] + wrist[:3, 2] * .115428
        return np.linalg.norm(tcp - self.o[:3])*1000

    def action(self, target):
        start = self.q.copy()
        change = np.clip(np.clip(target, LOW, HIGH)-start, -.2, .2)
        for j in range(1, TICKS+1):
            self.step(start + j/TICKS*change, 'REFERENCE')

    def oracle(self):
        """Align with the observed ball and hand over to force feedback."""
        end = self.goal(self.o[:3]*1000+[0, 0, 60], 1.24)
        start = self.q.copy()
        steps = int(HZ*max(1.3, 1.7*abs(end-start).max()))
        for j in range(steps):
            t = (j+1)/steps
            self.step(start+(end-start)*t*t*(3-2*t), 'ALIGN')
        self.pick(True)


def replay(scene, group, actions, setup, config):
    trial = Trial(str(scene['index']), q=np.array(setup['q_rad']),
                  **dict(config['settings'], seed=scene['seed'],
                         pt=np.array(config['settings']['pt'])+[*scene['offset'], 0]))
    start = trial.distance()
    issued = []
    switched = False
    if group == 'H':
        target = trial.goal(np.array(config['settings']['pt'])+[0, 0, 60], 1.24)
        actions = [trial.initial+(target-trial.initial)*min(1, (i+1)/20) for i in range(120)]
    if group != 'A':
        for command in actions:
            trial.action(command)
            issued.append(command)
            if group != 'B' and trial.distance() < setup['gates_mm'][group] and start-trial.distance() > 30:
                switched = True
                break
    if group == 'A' or switched:
        try:
            trial.oracle()
        except Deadline:
            pass
    trace = dict(a=np.array(trial.log), y=np.array(trial.control), sub=np.array(trial.sub),
                 init=trial.initial, raw=np.array(issued), drive=np.array(trial.drive))
    return trace, evaluate(trace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', type=int, choices=range(31), default=0)
    parser.add_argument('--groups', default='ABCDEFH')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--meshes', type=Path, default=MESHES)
    parser.add_argument('--commands', type=Path, default=HERE/'simulated_actions.csv')
    parser.add_argument('--table', type=Path, default=HERE/'paired.csv')
    args = parser.parse_args()
    if not args.groups or set(args.groups)-set('ABCDEFGH'):
        parser.error('Choose controller letters A through H.')
    args.out.mkdir(parents=True, exist_ok=False)
    config = json.loads((EXAMPLE/'config.json').read_text())
    setup = json.loads((HERE/'initial.json').read_text())
    scene = json.loads((HERE/'scenes.json').read_text())[args.scene]
    actions = []
    if set(args.groups)-set('AH'):
        with args.commands.open() as f:
            for row in csv.DictReader(f):
                if int(row['scene']) == args.scene:
                    assert int(row['tick']) == len(actions)
                    actions.append(np.array([float(row[f'j{k}']) for k in range(1,7)]))
        assert len(actions) == 120
    with args.table.open() as f:
        source = {r['group']:r for r in csv.DictReader(f) if int(r['scene']) == args.scene}
    with tempfile.TemporaryDirectory() as tmp:
        solver = Path(tmp)/'contact.so'
        subprocess.run(['g++', '-O3', '-fPIC', '-shared', '-I/usr/include/bullet',
                        str(EXAMPLE/'contact.cpp'), '-o', str(solver),
                        '-lBulletDynamics', '-lBulletCollision', '-lLinearMath'], check=True)
        mechanics.configure(config, args.meshes, solver)
        for group in args.groups:
            trace, result = replay(scene, group, actions, setup, config)
            digest = hashlib.sha256(trace['a'].tobytes()).hexdigest()
            np.savez_compressed(args.out/f'{args.scene}-{group}.npz', **trace)
            print(args.scene, group, result['outcome'], 'exact trace:', digest == source[group]['digest'])
            if (str(result['placed']) != source[group]['placed'] or
                    str(result['pick']) != source[group]['pick'] or result['veto'] != source[group]['veto']):
                raise SystemExit(f'Outcome differs from archived {group} in scene {args.scene}')


if __name__ == '__main__':
    main()
