"""Summarize full new experiment NPZ files. Private raw traces are optional."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'examples/minimal_physics_grasp'))
from evaluate import evaluate, geometry

HZ = 240
GROUPS = 'ABCDEFGH'


def summarize(root, scene, group):
    path = root / f'{scene}-{group}.npz'
    metadata = json.loads(path.with_suffix('.json').read_text()) if group != 'B' else {}
    with np.load(path) as data:
        trace = dict(data)
    a = trace['a']
    result = evaluate(trace)
    ball, tcp, _ = geometry(a)
    distance = np.linalg.norm(ball-tcp, axis=1)
    elapsed = len(a)/HZ
    gate = metadata.get('hand')
    prefix = metadata.get('approach_s', elapsed)
    start = metadata.get('start_mm')
    if start is None:
        start = json.loads((root/f'{scene}-A.json').read_text())['start_mm']
    policy = prefix if group in 'BCDEF' else 0.
    # G replays the prefix to reconstruct Bullet's manifold state, then audits C.
    contact = np.flatnonzero(a[:, 12].astype(int) & 96)
    index = round(prefix*HZ)
    if gate is not None:
        assert abs(distance[index-1]-gate) < 1e-5
    if group == 'G':
        with np.load(root/f'{scene}-C.npz') as paired:
            assert np.array_equal(paired['a'], a)
    return dict(scene=scene, group=group, start_mm=start, switch_mm=gate,
                gain_mm=start-gate if gate is not None else None,
                prefix_s=prefix, model_s=policy, model_fraction=policy/elapsed,
                gain_2s_mm=start-distance[2*HZ-1] if prefix >= 2 else None,
                min_prefix_mm=min(distance[:index]) if index else None,
                first_touch_s=(contact[0]+1)/HZ if contact.size else None,
                end_s=elapsed, at_cap=elapsed >= 24,
                completion_s=elapsed if result['placed'] else None,
                digest=hashlib.sha256(a.tobytes()).hexdigest(), **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--available', action='store_true', help='Only complete scene blocks')
    args = parser.parse_args()
    with args.out.open('w') as stream:
        writer = None
        for scene in range(31):
            if args.available and not (args.runs/f'{scene}-G.json').exists():
                continue
            for group in GROUPS:
                row = summarize(args.runs, scene, group)
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)


if __name__ == '__main__':
    main()
