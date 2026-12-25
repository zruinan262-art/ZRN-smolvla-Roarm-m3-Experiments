"""Reassess the M2-030 archive without using stage strings or online verdicts."""
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'examples/minimal_physics_grasp'))
from evaluate import evaluate


def reassess(root, old):
    name = old['name']
    folder = root/'runs'
    cfg = json.loads((folder/f'{name}.json').read_text())['cfg']
    with np.load(folder/f'{name}.npz') as arrays:
        trace = {key: arrays[key] for key in arrays.files if key != 'stage'}
    chunks = sorted((root/'policy').glob(f'{name}-*.json'))
    if chunks:
        trace['raw'] = np.array([json.loads(p.read_text())['action'] for p in chunks])
    score = evaluate(trace, cfg['hz'], torque=cfg['torque'])
    if old['eligible'] == 'False':
        score.update(pick=False, placed=False, outcome='excluded')
    return dict(name=name, old_pick=old['pick'], old_place=old['placed'],
                eligible=old['eligible'], **score)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with (args.archive/'scores.csv').open(encoding='utf-8-sig') as f:
        results = [reassess(args.archive, old) for old in csv.DictReader(f)]
    with args.output.open('x') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
