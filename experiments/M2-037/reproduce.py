"""Reintegrate one or more M2-037 Bullet trials offline on a CPU.

Geometry uses feedback from the simulated world. Policy command replay is a
numerical reproducibility check, and never counts as fresh policy inference.
"""
import argparse
from contextlib import contextmanager
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

try:
    import numpy as np
except ModuleNotFoundError as exc:
    raise SystemExit('Install the dependencies listed in examples/minimal_physics_grasp.') from exc

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parents[1] / 'examples' / 'minimal_physics_grasp'
sys.path.insert(0, str(EXAMPLE))
from evaluate import HIGH, LOW, evaluate
import mechanics
from run import MESHES

# The shoulder offset is a plant perturbation. All four references plan at 136 mm.
PROFILES = {
    'nominal': (136.0, 1.0, 240),
    'lower_shoulder': (126.059, 1.0, 240),
    'friction': (136.0, 0.8, 240),
    'time_step': (136.0, 1.0, 480),
}
COMMAND_HZ = 5
MAX_CHANGE_RAD = 0.2


def read_commands(model, case):
    """Read only simulated targets, in absolute radians, before the common limiter."""
    path = HERE / 'simulated_commands.csv'
    with path.open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream)
                if r['model'] == model and int(r['scene']) == case]
    if not rows or [int(r['index']) for r in rows] != list(range(len(rows))):
        raise ValueError('Missing or discontinuous target sequence')
    values = np.array([[float(r[f'J{k}']) for k in range(1, 7)] for r in rows])
    if not np.isfinite(values).all():
        raise ValueError('Non-finite target')
    return values


def geometry(arm):
    """Use ball ground truth for approach, then run the finite-motor grasp routine."""
    start = arm.q.copy()
    above = arm.o[:3] * 1000 + [0, 0, 60]
    end = arm.goal(above, 1.24)
    ticks = int(arm.hz * max(1.3, 1.7 * abs(end - start).max()))
    for tick in range(1, ticks + 1):
        t = tick / ticks
        arm.step(start + (end - start) * t * t * (3 - 2 * t), 'ALIGN_ORACLE')
    arm.pick(carry=True)


def replay(arm, targets):
    """Use the same command limits as in the original 5 Hz rollout."""
    ticks = arm.hz // COMMAND_HZ
    for target in targets:
        start = arm.q.copy()
        change = np.clip(np.clip(target, LOW, HIGH) - start,
                         -MAX_CHANGE_RAD, MAX_CHANGE_RAD)
        for tick in range(1, ticks + 1):
            arm.step(start + tick / ticks * change, 'CONTROL')


def simulate(config, scenes, case, profile, model, out, inspect=None):
    """Simulate the arm and evaluate it. Optionally report the scored trace."""
    height, friction, frequency = PROFILES[profile]
    scene = scenes['trials'][case]
    assert scene['id'] == case
    mechanics.joints[2][2, 3] = height / 1000 - mechanics.joints[0][2, 3]
    settings = dict(config['settings'], seed=scene['seed'], pt=scene['pt'],
                    mu=friction, hz=frequency)
    arm = mechanics.Sim(model, q=np.array(scenes['initial_q']), **settings)
    assert abs(arm.matrix(arm.q)[2, 2, 3] * 1000 - height) < 1e-6
    if model == 'geometry':
        geometry(arm)
        targets = None
    else:
        targets = read_commands(model, case)
        replay(arm, targets)

    trace = dict(a=np.asarray(arm.log), init=arm.initial, sub=np.asarray(arm.sub),
                 drive=np.asarray(arm.drive), y=np.asarray(arm.control))
    if targets is not None:
        trace['raw'] = targets
    scores = evaluate(trace, frequency, np.array(config['box_mm'][:2]), arm.torque)
    label = f'{profile}-{model}-{case:02d}'
    if out is not None:
        with (out / (label + '.npz')).open('xb') as stream:
            np.savez_compressed(stream, **trace)
        with (out / (label + '.json')).open('x') as stream:
            json.dump(scores, stream, indent=2, allow_nan=False)
    if inspect is not None:
        inspect(trace, frequency)
    return scores


def check(scores, case, profile, model):
    """Report deviations. A rejected trial can be correctly reproduced."""
    with (HERE / 'trials.csv').open(newline='') as stream:
        rows = [r for r in csv.DictReader(stream) if r['model'] == model
                and r['profile'] == profile and int(r['scene']) == case]
    if len(rows) != 1:
        raise ValueError('Reference is missing or ambiguous')
    r = rows[0]
    differs = []
    for key in ('near', 'touched', 'both', 'stable', 'lift', 'physical_grasp',
                'released', 'settled', 'table', 'pick', 'placed'):
        if int(scores[key]) != int(r[key]):
            differs.append(key)
    for key, tol in [('peak_mm', .01), ('min_mm', .01), ('hold_s', .0001)]:
        if abs(float(r[key]) - scores[key]) > tol:
            differs.append(key)
    if scores['veto'] != r['veto']:
        differs.append('veto')
    return differs


@contextmanager
def solver_context(config, meshes, include):
    """Compile the public Bullet kernel locally, scoped to the experiment."""
    with tempfile.TemporaryDirectory() as temp:
        solver = Path(temp) / 'contact.so'
        subprocess.run(['g++', '-O3', '-fPIC', '-shared', '-I' + str(include),
                        str(EXAMPLE / 'contact.cpp'), '-o', str(solver),
                        '-lBulletDynamics', '-lBulletCollision', '-lLinearMath'], check=True)
        mechanics.configure(config, meshes, solver)
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', type=int, default=0, choices=range(18))
    parser.add_argument('--all', action='store_true', help='All 18 matched targets')
    parser.add_argument('--profile', choices=tuple(PROFILES) + ('all',), default='nominal')
    parser.add_argument('--model', default='geometry', help='geometry or an exported policy ID')
    parser.add_argument('--out', type=Path, help='New directory for optional traces')
    parser.add_argument('--meshes', type=Path, default=MESHES)
    parser.add_argument('--include', type=Path, default=Path('/usr/include/bullet'))
    args = parser.parse_args()
    if args.model != 'geometry' and args.profile != 'nominal':
        parser.error('The published command checks use only the nominal profile.')
    if not args.model.isalnum() or not args.model.isascii():
        parser.error('Invalid model ID')
    if not shutil.which('g++') or not (args.include / 'btBulletDynamicsCommon.h').is_file():
        parser.error('Need g++ and the Bullet headers. See the CPU example.')
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=False)

    config = json.loads((EXAMPLE / 'config.json').read_text())
    scenes = json.loads((HERE / 'scenes.json').read_text())
    cases = list(range(18)) if args.all else [args.case]
    profiles = list(PROFILES) if args.profile == 'all' else [args.profile]
    differences = 0
    with solver_context(config, args.meshes, args.include):
        for profile in profiles:
            trials = []
            for case in cases:
                scores = simulate(config, scenes, case, profile, args.model, args.out)
                trials.append(scores)
                diff = check(scores, case, profile, args.model)
                differences += bool(diff)
                print(profile, args.model, case, scores['outcome'],
                      f"peak {scores['peak_mm']:.2f} mm, hold {scores['hold_s']:.3f} s",
                      'differs in ' + ', '.join(diff) if diff else 'match', flush=True)
            print('Count', len(trials), 'picks', sum(x['pick'] for x in trials),
                  'placements', sum(x['placed'] for x in trials), flush=True)
    if differences:
        raise SystemExit(f'{differences} trials differ from the reference. Check the build and solver versions.')


if __name__ == '__main__':
    main()
