# M2-044 · Why does pre-opening change the approach?

[Overview](../../README.md) · [Previous experiment](../M2-043/) · [336 trial summaries](shifts.csv) · [Figure source](plot.py)

**January 1, 2027.** The gripper angle was the strongest of the two inputs I compared at three seconds. In 47 of 48 matched comparisons, restoring the J6 state alone kept the tool closer to the baseline than restoring the wrist view alone. **No trial produced a pick.**

![Paired tool offsets at three seconds, with one point below the equal-distance line](paired.svg)

## How to read the figure

Each dot compares two simulated runs against the same unmodified trajectory. The axes measure displacement from that trajectory, in millimeters. A dot above the diagonal favors restoring J6. The exception was round six at E, noise draw 2. Restoring J6 gave 30.98 mm of drift and restoring the wrist view gave 11.15 mm.

## Matched conditions

I used round six and round seven at step 1,821, six fixed ball positions, and four noise draws. The 48 comparisons reuse the same six positions. Each 24-second simulation ran at 240 Hz with five targets per one-second block. The initial intervention aimed for a 55 mm gap. Before returning control, I changed selected inputs to the policy. For a camera substitution, I rendered the current scene with the reference gripper angle. The policy never received the baseline arm commands.

| Input condition | CSV mask | Runs | Median drift at 3 s | Median closest approach |
|---|---:|---:|---:|---:|
| Unmodified reference | −1 | 48 | 0 mm | 93.24 mm |
| Pre-open with current observations | 0 | 48 | 52.95 mm | 108.73 mm |
| Restore J6 state only | 1 | 48 | 6.07 mm | 103.57 mm |
| Restore wrist view only | 2 | 48 | 41.28 mm | 109.10 mm |
| Restore all three inputs | 7 | 48 | 0 mm | 92.73 mm |
| Keep the initial J6 reading | 9 | 48 | 6.07 mm | 99.03 mm |

The other 48 trials cover masks 3 through 6 on the first noise draw. Mask bits 1, 2 and 4 indicate J6, wrist view and external view. Mask 9 is a separate fixed-state diagnostic. Of the 336 total trials, 24 reused historical runs. Counts across reports overlap.

## What this establishes

Reducing drift did little for the closest approach. For example, the median drift fell from 52.95 to 6.07 mm when I restored J6, while the median closest approach remained over 100 mm. The feedback intervention isolates a reason for trajectory changes. It cannot establish that the reference trajectory can grasp the ball. Substituting recorded observations belongs in simulation only.

The CSV uses model, rep and cell as the matching key. The shift3 column measures displacement from the reference tool position at three seconds. The min_mm column measures the smallest tool-to-ball distance across the full run. Use [the checker](../LELAB-006/verify.py) to reproduce the comparison and run `python3 experiments/M2-044/plot.py` to regenerate the figure.

[Experiment archive](../) · [Project documentation](../../docs/)
