"""Export only generated 5 Hz policy targets. No robot recordings or images."""
import csv
import sys
from pathlib import Path
import numpy as np

if __name__ == '__main__':
    root = Path(sys.argv[1])
    with open(sys.argv[2], 'x') as f:
        out = csv.writer(f, lineterminator='\n')
        out.writerow(['scene', 'tick', 'j1', 'j2', 'j3', 'j4', 'j5', 'j6'])
        for scene in range(31):
            with np.load(root/f'{scene}-B.npz') as data:
                actions = data['raw']
            assert actions.shape == (120, 6) and np.isfinite(actions).all()
            for tick, target in enumerate(actions):
                out.writerow([scene, tick, *target])
