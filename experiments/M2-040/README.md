# M2-040 · When is an observation ready?

[Overview](../../README.md) · [Round six](../M2-039/) · [GPU benchmark](../M2-041/) · [RoArm Lab](../LELAB-005/)

**December 28, 2026.** A short, stationary hardware check returned all 26 status replies. Only **12 of 26** had a fresh pair of RGB images under the existing timing rule. The arm received no motion commands. All predictions on this scene ran after acquisition ended.

## Reconstructing the offline input

I froze Round6-R2Q-Geo at step 1,821 and rebuilt five validation windows from EP-067. The inputs cover preparation, approach, alignment, closure and lift. With matched noise, the independent CPU loader reproduced the original model's joint displacements and absolute targets exactly on these five windows. The mean absolute error against the human demonstration was 1.258° across 150 target angles.

The historical replay found 636 usable image pairs in 853 feedback slots. The validation index for the same episode supplied [383 prediction windows](../LELAB-005/), each with five future joint labels. These two counts answer different questions. Repeated timing calls do not add new observations. The initial CPU run averaged 3,225.74 ms over 30 calls. The later [M2-041 comparison](../M2-041/) used its own CPU baseline.

In stage B, two GPU configurations each ran 50 offline predictions. For each configuration the five matched-noise checks agreed with its own saved reference. These checks tested the inference pipeline without a live control loop.

## C.1-027 · Static observation

The ball was already in the basket and the gripper was nearly closed. This scene differs from a pickup at position E. For each feedback arrival I selected distinct frames already available to the host, with ages from 0 to 50 ms inclusive. A missing match remained missing.

| Age of the latest available wrist frame | Replies | Accepted image pairs |
|---|---:|---:|
| 0–50 ms | 12 | 12 |
| Over 50 through 100 ms | 8 | 0 |
| Over 100 ms | 6 | 0 |
| **Total** | **26** | **12** |

The fixed camera stayed inside the time limit throughout. It delivered 29.85 frames/s and the wrist camera delivered 8.31 frames/s. Every rejection involved an old wrist frame. The cause of the wrist cadence remains open.

| Measurement | Result | Interpretation |
|---|---:|---|
| Request to complete status reply | 49.17 ms mean | Host round trip |
| Interval between replies | 200.16 ms mean | Host scheduled queries about every 200 ms |
| Interval between accepted pairs | 437.03 ms mean | 11 intervals between 12 accepted observations |
| Replies carrying independently verified sample ages for all axes | 0/26 | A fresh reply leaves the age of individual joint readings unresolved |

This short run cannot establish the hardware's maximum feedback rate. The software review blocked motion because individual joint sample ages were unknown.

## How sensitive was the first prediction?

With one fixed noise sample, all 12 observations produced a first-step request to close the gripper farther. I then reused the last observation with nine more noise samples, giving **21 predictions in total**. Across the ten noise inputs for that single observation, the nominal vertical displacement of a fixed finger reference ranged from −18.01 to +17.85 mm. Seven pointed down and three up. These are forward-kinematic estimates. The arm stayed stationary.

Mean inference time including tensor transfers was 131.75 ms in this post-capture test. It excludes live acquisition, waiting for a usable pair and actuation. The [benchmark](../M2-041/) measures a different interval that includes reading stored images.

## Decision

Keep hardware motion disabled. The next checks concern wrist image timing, joint feedback freshness, measured finger and table geometry, stopping behavior and independent supervision. No unloaded step or autonomous grasp took place. Demo V4 filming is deferred. The planned grasp criterion remains a ball lift of at least 20 mm held for two continuous seconds.

[Experiment archive](../) · [Project documentation](../../docs/)
