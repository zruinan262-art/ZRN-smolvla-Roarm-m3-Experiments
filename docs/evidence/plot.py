"""Regenerate the historical panels from M2 run folders. No image data required."""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

root = Path(sys.argv[1])
plt.rcParams.update({'svg.fonttype': 'none', 'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.axisbelow': True})
colors = ['#006962', '#315fa0', '#bd5806']
fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), constrained_layout=True)
for i, (ax, path) in enumerate(zip(axes, ['M2-013', 'M2-016/logs', 'M2-018/logs'])):
    rows = [json.loads(x) for x in (root/path/'metrics.jsonl').read_text().splitlines()]
    loss = np.array([x['loss'] for x in rows])
    steps = [x['step'] for x in rows]
    assert np.all(np.diff(steps) == 1)
    ax.plot(steps[39:], np.convolve(loss, np.ones(40)/40, 'valid'), color=colors[i])
    ax.set(title=f'Round {i+1}  ·  {len(rows):,} steps', xlabel='Update', ylim=(0, None))
    ax.grid(axis='y', alpha=.25)
axes[0].set_ylabel('Training loss · trailing 40 steps')
fig.savefig('loss.svg')
data = np.load(root/'M2-019/common.npz')
target = data['target']
# Select by observed motion alone. No policy outcome enters the selection.
motion = np.max(abs(target - data['q'][:, None]), axis=(1, 2))
moving = np.flatnonzero(motion > np.deg2rad(5))
idx = moving[np.argsort(motion[moving])[len(moving)//2]]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), constrained_layout=True)
for ax, j in zip(axes, [1, 2, 5]):
    for key, label, color in [('target', 'Next-state label', '#172638'),
                              ('second', 'Round 2 · 800', colors[0]),
                              ('best', 'Round 3 · 600', colors[2])]:
        values = np.r_[data['q'][idx, j], data[key][idx, :, j]]
        ax.plot(np.arange(6)/5, np.degrees(values), '.-', label=label, color=color)
    ax.grid(alpha=.2)
    ax.set(title=f'J{j+1}', xlabel='Time from observation (s)')
axes[0].set_ylabel('Joint angle (degrees)')
axes[0].legend(fontsize=9)
fig.suptitle(f'M2-019 · window {idx} (zero-based) · one open-loop prediction per model')
fig.savefig('window.svg')
print(idx,len(moving))
