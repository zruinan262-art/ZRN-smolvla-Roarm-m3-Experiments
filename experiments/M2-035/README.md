# M2-035 · Which demonstrations reach the policy?

**A small change in the pairing rate hid a large change in temporal continuity.** Reselecting camera frames across entire recordings added only 33 valid observations. It recovered 694 one-step labels and 2,143 five-step windows. This algorithm can use later information to select an earlier frame. I chose a stricter timestamp cutoff for [round five](../M2-036/) and documented the resulting loss of data.

## From collection to training

The experiment used the instruction *Pick up the red ball and put it into the basket.* The operator used a phone to control the physical arm. The recording system sampled front and wrist images with six joint angles on a common host clock at 5 Hz. This does not synchronize exposures. A target is the next measured pose. The phone commands themselves were unavailable.

| Recording cohort | Human successes | Mean duration | Original valid slots | One-step labels | Five-step windows |
|---|---:|---:|---:|---:|---:|
| Original, three approximate positions | 12 | 115.42 s | 6,826 / 6,928 | 5,706 | 4,020 |
| Grid, six approximate positions | 24 | 81.76 s | 9,725 / 9,809 | 8,173 | 6,011 |

The grid cohort contains twice as many episodes but only 43.2% more one-step labels. Mean duration fell by 29.2%. The rate of usable labels per recorded second stayed close to 4.1. Shorter pauses, a different mix of positions and faster motions limit direct comparisons.

The operator labeled 36 recordings successful. An AI-assisted audit checked joint feedback, key frames from both views and the timing of each transition. Seven episodes required exclusion of earlier retries. One had a gap at release that the timestamp cutoff recovered locally. Another showed the ball leaving the fingers without clear evidence of active opening. I excluded that whole episode. The [screening table](screening.csv) reports only anonymized counts and decisions.

## How a window survives

![Pairing and window counts by method](figures/sampling.svg)

- **R0** retains the original choices. **R1** optimizes pair selection across a recording. On the grid data, R1 changed 648 previously valid pairs. Compared with reselecting only from a prefix, 286 slot choices changed, including 276 action inputs.
- **R2** freezes a choice at joint feedback receipt. Both frames must come from the current slot and have host timestamps within the preceding 50 ms. Within this set the rule prefers regular spacing, then freshness and low skew. It never reuses a missing frame.
- An edge requires adjacent valid slots within the same episode and movement segment. Intervals for request, reply and both image streams must each lie in [150, 250] ms. Joint range checks and a maximum change of 0.20 rad per joint apply to every edge. Five consecutive edges require six slots.
- Of the 694 extra R1 edges, 60 had an invalid endpoint in R0. Another 321 failed the front interval, 243 the wrist interval and 70 both. A single recovered edge can repair multiple overlapping sequences. See [signed changes by reason](changes.csv) and [all pairing counts](pairing.csv).

**Remaining timing uncertainty.** R2 enforces a timestamp cutoff. The actual time that decoded frames entered the application buffer was unavailable. Requiring a further 5 ms margin reduced the grid cohort from 1,531 to 798 five-step windows before exclusions. All 16,737 recorded slots were checked against [the portable implementation](causal.py). Its stricter live option requires logged receipt times. The small examples in [verify.py](verify.py) only test boundary behavior.

## How much of the old state gap remains?

![Joint range and neighborhood coverage of historical queries](figures/support.svg)

The diagnostic uses the same 1,341 historical test action starts throughout. Pooling the original six training episodes and 18 grid candidates reduced the count outside J4's range from 806 to 5. Under the final R2 screening, no query exceeded the J4 range. Yet 542 exceeded the J6 range and only 163 had a six-angle neighbor within 5° in at least two training episodes. The distance is the root mean square of the six joint differences in degrees. The 5° J3–J4 cell count measures a separate two-dimensional projection.

[Coverage statistics](coverage.csv) · [Per-joint quantiles](joints.csv). In the tables, `h6` and `h12` denote the original training episodes and full cohort. `n18` and `n24` denote the grid training candidates and full cohort. `merged` uses all original training-candidate transitions. `causal_edges` and `train_seen` use screened R2 transitions and five-step starts respectively. The test episodes have been inspected repeatedly. They are historical diagnostics.

## Human failures in the six-position grid

| Row | Left | Center | Right |
|---|---:|---:|---:|
| Far | A · 4/11 | B · 4/8 | C · 4/6 |
| Near | D · 4/9 | E · 4/5 | F · 4/6 |

Each cell stopped after four operator successes. These ratios describe the collected attempts and cannot establish a difficulty ranking. The [21 primary failure labels](grid.csv) include nine cases in which the ball escaped during closure, five without effective closure, four losses during lift and three other cases. Three additional sessions timed out on stale images and are excluded from the fractions. The outcome labels came from the operator. The failure categories are provisional interpretations of visible motion and feedback. The recordings cannot establish contact force. No failure or timeout entered behavior cloning.

The [attempt sequence](retries.csv) changes the interpretation of this grid. Failures per block fell from **10 to 6, 3 and 2**. A needed at least one retry in every block. Excluding the first block leaves three failures each at A and B. Practice, trial order and position remain confounded. Interruptions count separately.

## Why change the training protocol?

In [round four](round4.csv), 300 updates at batch size one covered 300 of 2,092 five-step windows (14.34%) in each unweighted group. The front, wrist and dual-view policies touched the ball in 2, 4 and 0 of six historical simulated trials, respectively. None achieved a grasp. The weighted run sampled 267 distinct windows. A blank field indicates that this particular comparison has no matching entry.

The [M2-033 diagnostic](drift.csv) found a mean predicted J6 change of −22.01° after five steps on 18 stationary samples, with zero recorded change. Positive J6 opens the gripper. For 22 release samples, the mean prediction was −2.68° compared with +8.96° in the feedback. This fixed round-four dual-view checkpoint motivated a matched comparison of absolute and relative targets.

## Verify the release

```sh
python3 verify.py
python3 figures.py
```

The first command uses the Python 3.10+ standard library. It checks row totals, split counts, attribution and timestamp rules. The second uses Matplotlib to rebuild the graphics. Reproducing the episode screening requires access to the private recordings and an independent review of ambiguous events. No source camera frames or individual joint traces are included.

[Portfolio](../../README.md) · [Training](../M2-036/) · [Physics](../M2-037/)

[Experiment archive](../) · [Project documentation](../../docs/)
