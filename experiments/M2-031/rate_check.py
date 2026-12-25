"""Exploratory 5 Hz reference-rate sensitivity with the same 240 Hz servo.

Reintegrate only branches with a geometry segment. A policy-only run or an
unreached gate has identical inputs by construction. Reuse its score once.
"""
import csv
import json
from math import ceil
import sys
import tempfile
import subprocess
import numpy as np

from replay import (Path, HERE, EXAMPLE, Trial, TICKS, MESHES, mechanics, evaluate,
                    Deadline)


class FiveHz(Trial):
    def block(self, target, grip=False):
        """One 200 ms reference interval, retaining the native low-level force loop."""
        start = self.q.copy()
        self.references.append(target)
        change = np.clip(np.clip(target, mechanics.lo, mechanics.hi)-start, -.2, .2)
        for step in range(1,TICKS+1):
            self.step(start + step/TICKS*change, 'SERVO', grip)

    def ramp(self, duration, goal, grip=False):
        """Sample the cubic plan at five references per second, rounding duration up."""
        start = self.q.copy()
        blocks = ceil(duration*5)
        for k in range(1, blocks+1):
            u = k/blocks
            self.block(start + (goal-start)*u*u*(3-2*u), grip)

    def oracle(self):
        top = self.goal(self.o[:3]*1000+[0,0,60], 1.24)
        self.ramp(max(1.3,1.7*abs(top-self.q).max()), top)
        self.ramp(.24, self.q)
        point = self.target.copy()
        point[:2] = self.o[:2]*1000
        self.ramp(.8, self.goal(point+[0,0,25],1.24))
        self.ramp(.85, self.goal(point,1.24))
        for _ in range(25):
            self.block(self.q, True)
            if min(self.o[30],self.o[32]) > .4:
                break
        self.ramp(.32, self.q, True)
        top = point+[0,0,60]
        goal = self.goal(top,.8)
        self.ramp(1.25,goal,True)
        self.ramp(2.4,goal,True)
        if self.o[2] > .045 and int(self.o[6]) & 96 == 96:
            top = mechanics.box+[-16,-6,98]
            self.goal = lambda p, a: mechanics.ik(p,a,.83,self.cfg['x'],self.cfg['z'])
            goal = self.goal(top,.8)
            self.ramp(3, goal, True)
            self.ramp(.65, goal, True)
        end = self.goal(top,1.32)
        self.ramp(.85,end)
        self.ramp(1.4,end)


def run_scene(scene, group, cfg, setup, root, dest):
    i = scene['index']
    source = root/f'{i}-{group}.npz'
    if group == 'A':
        count = 0
    else:
        old = json.loads(source.with_suffix('.json').read_text())
        if old['hand'] is None:
            return
        count = round(old['approach_s']*5)
    with np.load(source) as saved:
        trial = FiveHz(str(i), q=np.array(setup['q_rad']),
                       **dict(cfg['settings'],seed=scene['seed'],
                              pt=np.array(cfg['settings']['pt'])+[*scene['offset'],0]))
        trial.references = []
        for command in saved['raw'][:count]:
            trial.block(command)
        if count:
            assert np.array_equal(saved['a'][:count*TICKS],np.array(trial.log))
    try:
        trial.oracle()
    except Deadline:
        pass
    trace = dict(a=np.array(trial.log), y=np.array(trial.control), sub=np.array(trial.sub),
                 init=trial.initial, raw=np.array(trial.references), drive=np.array(trial.drive))
    result = evaluate(trace)
    np.savez_compressed(dest/source.name, **trace)
    (dest/source.with_suffix('.json').name).write_text(json.dumps(result, default=float))
    print(i,group,result['outcome'],flush=True)


def main():
    src, dest = map(Path,sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    setup = json.loads((HERE/'initial.json').read_text())
    cfg = json.loads((EXAMPLE/'config.json').read_text())
    scenes = json.loads((HERE/'scenes.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        lib = Path(tmp)/'contact.so'
        subprocess.run(['g++','-O3','-fPIC','-shared','-I/usr/include/bullet',
                        str(EXAMPLE/'contact.cpp'),'-o',str(lib),'-lBulletDynamics',
                        '-lBulletCollision','-lLinearMath'],check=True)
        mechanics.configure(cfg, MESHES, lib)
        for i in map(int,sys.argv[3:]):
            for group in 'AHCDEF':
                if not (dest/f'{i}-{group}.json').exists():
                    run_scene(scenes[i], group, cfg, setup, src, dest)


if __name__ == '__main__':
    main()
