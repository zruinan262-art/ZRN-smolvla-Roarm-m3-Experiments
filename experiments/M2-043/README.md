# M2-043 · Does a wider opening help?

[Overview](../../README.md) · [Previous experiment](../M2-042/) · [72 trial summaries](gains.csv) · [Next experiment](../M2-044/)

**December 30, 2026.** Multiplying positive J6 increments by four made round six open at all six positions. At every gain the tool still reached the 50 mm region at only B and E. No trial produced a pick.

## Intervention

Each policy predicts five increments relative to the same observation. I scaled only positive J6 increments, kept the remaining predictions unchanged and fed the resulting images and angles back into the policy. The simulator retained its range, rate, contact and collision checks.

| Positive gain | R6 active opening | R7 active opening | Within 50 mm across both | Picks |
|---|---:|---:|---:|---:|
| 1× | 1/6 | 2/6 | 4/12 | 0/12 |
| 1.5× | 5/6 | 1/6 | 4/12 | 0/12 |
| 2× | 4/6 | 3/6 | 4/12 | 0/12 |
| 3× | 6/6 | 5/6 | 4/12 | 0/12 |
| 4× | 6/6 | 5/6 | 4/12 | 0/12 |

Here an active opening starts at 10° or less and increases by more than 5° over a block of simulated motion. M2-042 scores the predicted endpoint offline. These measurements answer different questions.

## The closest pass

At E with round six and 4× gain, the tool came within 23.20 mm of the ball. The finger gap was 48.01 mm, wider than the 40 mm ball. Yet the tool center was offset by 19.61 mm horizontally and 12.39 mm vertically. Opening wider left the ball outside a useful grasp.

The remaining 12 rows labeled Oracle replaced only J6 with a geometry-based controller. The policy still controlled the first five joints. None came within 50 mm. I then tested how changing J6 affected the path of the other joints.

In the CSV, A0 through A4 denote the five gain levels. Each group covers positions A through F. The Oracle rows have no gain. All results are from Bullet.

[Experiment archive](../) · [Project documentation](../../docs/)
