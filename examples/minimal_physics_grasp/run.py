"""Compile the local contact kernel and execute one offline dynamic grasp."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

try:
    import numpy as np
    import mechanics
    from evaluate import evaluate
except ModuleNotFoundError as exc:
    raise SystemExit(f'Missing {exc.name}. See requirements.txt and README.md.') from exc

HERE = Path(__file__).resolve().parent
MESHES = HERE.parents[1] / 'src/roarm_main/roarm_description/meshes/roarm_m3'


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--meshes', type=Path, default=MESHES)
    parser.add_argument('--out', type=Path, default=Path('grasp-output'))
    parser.add_argument('--include', type=Path, default=Path('/usr/include/bullet'))
    args = parser.parse_args()
    if not shutil.which('g++') or not (args.include/'btBulletDynamicsCommon.h').is_file():
        parser.error('Need g++ and libbullet-dev. Specify --include for a nonstandard installation.')
    config = json.loads((HERE/'config.json').read_text())
    np.random.seed(config['settings']['seed'])
    if args.out.exists():
        parser.error('Choose a fresh --out directory to preserve previous trials.')
    with tempfile.TemporaryDirectory() as tmp:
        solver = Path(tmp)/'contact.so'
        subprocess.run(['g++', '-O3', '-fPIC', '-shared', '-I'+str(args.include),
                        str(HERE/'contact.cpp'), '-o', str(solver),
                        '-lBulletDynamics', '-lBulletCollision', '-lLinearMath'], check=True)
        try:
            mechanics.configure(config, args.meshes, solver)
        except FileNotFoundError as error:
            parser.error(f'Missing robot mesh {error.filename}. See --meshes.')
        sim = mechanics.Sim('reference', **config['settings'])
        sim.pick(carry=True)
        trace = dict(a=np.asarray(sim.log), init=sim.initial, drive=np.asarray(sim.drive),
                     sub=np.asarray(sim.sub), y=np.asarray(sim.control))
        result = evaluate(trace, sim.hz, np.array(config['box_mm'][:2]), sim.torque)
        args.out.mkdir(parents=True)
        np.savez_compressed(args.out/'trace.npz', **trace)
        report = json.dumps(result, indent=2, default=float, allow_nan=False)
        (args.out/'metrics.json').write_text(report+'\n')
        print(report)


if __name__ == '__main__':
    run()
