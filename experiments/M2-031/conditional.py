"""Re-score only the oracle suffix after exact state reconstruction.

G rebuilds the C switch state by integrating the recorded prefix, including
velocities, loads and solver memory. This is conditional on reaching the gate.
No independent scene or counterfactual benefit is attributed to G.
"""
import csv
import json
import sys
import numpy as np
from extract import HZ, evaluate, Path


def measure(root, i):
    gate = json.loads((root/f'{i}-G.json').read_text())
    if gate['hand'] is None:
        return None
    with np.load(root/f'{i}-G.npz') as data:
        cut = round(gate['approach_s'] * HZ)
        a = data['a']
        sub = data['sub']
        if len(sub):
            sub = sub[sub[:, 0] >= cut]
        with np.load(root/f'{i}-C.npz') as paired:
            assert np.array_equal(a, paired['a'])
        suffix = dict(a=a[cut:], init=a[cut-1, :6], drive=data['drive'][cut:],
                      sub=sub, y=data['y'][cut:])
        score = evaluate(suffix)
        return dict(scene=i, switch_mm=gate['hand'], remaining_s=24-cut/HZ,
                    prefix_contact=bool(a[:cut, 12].any()),
                    prefix_guard=bool(a[:cut, 63].any()), **score)


if __name__ == '__main__':
    rows = [measure(Path(sys.argv[1]), i) for i in range(1, 31)]
    with open(sys.argv[2], 'w') as output:
        writer = csv.DictWriter(output, fieldnames=list(next(filter(None, rows))), lineterminator='\n')
        writer.writeheader()
        writer.writerows(filter(None, rows))
