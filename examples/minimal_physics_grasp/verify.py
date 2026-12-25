"""Read a freshly simulated raw trace and recompute all physical checks."""
import json
from pathlib import Path
import sys

try:
    import numpy as np
    from evaluate import evaluate
except ModuleNotFoundError:
    sys.exit('Install NumPy in your CPU environment before verification.')


def check(path):
    reference = json.loads(Path(__file__).with_name('expected_results.json').read_text())
    with np.load(path/'trace.npz', allow_pickle=False) as trace:
        actual = evaluate(trace)
    if not all(actual[field] for field in ('pick', 'placed', 'released', 'settled')):
        sys.exit(f'Physical checks failed: {actual}')
    for field, spec in reference.items():
        if abs(actual[field]-spec['value']) > spec['tolerance']:
            sys.exit(f'Reference mismatch: {field} = {actual[field]}')
    print(f"PASS | lift {actual['peak_mm']:.2f} mm | hold {actual['hold_s']:.2f} s | placed")


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else Path('grasp-output'))
