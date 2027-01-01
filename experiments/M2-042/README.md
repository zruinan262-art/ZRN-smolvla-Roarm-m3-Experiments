# M2-042 · When should the gripper open?

[Overview](../../README.md) · [Round six](../M2-039/) · [Paired measurements](pairs.csv) · [Next experiment](../M2-043/)

**December 30, 2026.** I trained a seventh model to distinguish opening from holding at similar poses. Round six still recognized one more opening window. Both models issued seven false openings.

## Matched validation

I tested checkpoint 1,821 from both rounds on 37 pairs from nine validation demonstrations. Each pair contains one opening and one hold window with shared sampling noise. The CSV reports the fifth predicted J6 displacement in degrees relative to the observation. A prediction above 5° counts as opening.

| Criterion | Round 6 | Round 7 |
|---|---:|---:|
| Open when demonstrated | 15/37 | 14/37 |
| Open during a hold | 7/37 | 7/37 |
| Both decisions correct in a pair | 8/37 | 7/37 |
| Open prediction larger than hold prediction | 31/37 | 31/37 |

The ordering often looked right even when neither prediction crossed the threshold. That suggested testing the size of the opening command separately from its timing.

## Closed-loop check

In Bullet, each model approached within 50 mm at B and E. Neither picked up the ball in six trials. At E, round seven pushed the ball horizontally by 33.33 mm with one finger. The two fingers never held it together. I kept round six as the reference for [single-step review](../LELAB-006/).

The same positions and overlapping validation windows recur across experiments. A one-window difference is too small to establish a general ranking.

[Experiment archive](../) · [Project documentation](../../docs/)
