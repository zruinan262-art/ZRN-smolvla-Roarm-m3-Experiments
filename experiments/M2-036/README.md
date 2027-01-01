# M2-036 · Does action representation affect closed-loop grasping?

A five-step target represents one second of measured feedback at 5 Hz. The pretraining recipe used a 20 Hz source. Reinterpreting five predicted steps at a different cadence changes the time horizon. A small error near a stationary pose does not establish that the closing and release actions occur at the right time.

## Dataset

Only real front and wrist observations from successful phone demonstrations were used. The [timing audit](../M2-035/) explains the selection of R2 and the loss of event coverage. The same observation and target masks apply to all round-five arms.

| Split | Episodes | Five-step starts | Distinct target transitions | Closure / release starts |
|---|---:|---:|---:|---:|
| Train | 23 | 1,515 | 2,983 | 51 / 44 |
| Validation | 9 | 604 | 1,172 | 16 / 22 |
| Historical test | 3 | 226 | 470 | 7 / 2 |

The six original training episodes were joined with 17 screened grid episodes from collection groups 1–3. Group 4 augments validation. No episode crosses splits. Only the training split supplies state and action statistics. The old test split is a diagnostic set. Group 8 remains reserved for a future independent evaluation.

The fixed instruction is *Pick up the red ball and put it into the basket.* The fixed camera supplies the first channel and the wrist camera the second. Both inputs are RGB images padded to 256 × 256 after applying each camera's crop. Current angles are in radians. Positive J6 opens the fingers.

## Controlled comparison

| Group | Supervision or intervention | Control |
|---|---|---|
| A | Absolute poses `q(t+k)` for k from 1 to 5 | Action expert only |
| B | Displacements `q(t+k) − q(t)` | Same initial weights, order, images, states, noise and updates |
| C | More sampling of alignment, closure, lift and release after the first pass | Same first epoch as the better A/B validation candidate |
| D | Feasibility check for the visual connector and action expert | Same first five updates as the corresponding expert-only run |

Each B target uses the same observed reference pose. Inference adds that pose once to each decoded displacement. The model never cumulatively sums the five values. Each representation has its own training-only action normalization. The current-observation normalization is shared.

The main optimizer is AdamW with a 2 × 10⁻⁵ peak learning rate, a cosine decay toward 2 × 10⁻⁶ over three passes, weight decay 0.01 and a gradient norm cap of 1. A complete pass is 378 batches of four followed by three more samples in one update. The fixed seed is 8036. Current-image features are cached only with a frozen observation encoder. The cache holds the floating-point attention keys and values for the observation prefix. A local equivalence check matched full-path inference and measured a relative gradient difference below 10⁻⁶ on the test input.

## What does normalization emphasize?

The 95 closure or release windows account for 6.3% of the 1,515 training starts. They contribute **2.35%** of the sum of squared standardized J6 targets under absolute supervision and **42.66%** under displacement supervision. With the same fixed displacement scales, their share reaches 84.0% and 82.6% in C's two resampled passes. Those passes visit 854 and 864 distinct starts apiece. This describes the targets. It does not measure their contribution to the gradient.

Wrist roll is unusually concentrated. One recording contributes 95.8% of the squared standardized absolute J5 targets. Displacement supervision has a different tail, with 14 windows from three recordings exceeding six standard deviations on this axis. Global gradient clipping was active at all 1,137 updates in B and C and at 954 in A. Clipping rescales the whole gradient, so attributing it to one joint would require a separate experiment. [Target statistics](scaling.csv) · [Exposure and pre-clip gradients](exposure.csv)

## How much of the demonstrated motion did the model predict?

A policy that barely moves can have a small absolute error. I compare each forecast with a baseline that holds all six joints fixed. For this diagnostic, both absolute and displacement forecasts are expressed as changes from the same current pose. Let **y** be the observed changes and **p** the predictions over five steps, measured in degrees.

| Quantity | Definition | Interpretation |
|---|---|---|
| Projection | sum(**y** · **p**) / sum(‖**y**‖²) | Predicted component along the demonstrated motion |
| Amplitude ratio | √[sum(‖**p**‖²) / sum(‖**y**‖²)] | Scale of the movement, including motion in other directions |
| Squared error reduction | 1 − sum(‖**p** − **y**‖²) / sum(‖**y**‖²) | Positive values improve on the hold baseline |

The sums pool the stated subset. Ratios emphasize large movements. For near-stationary windows, I report drift in degrees because the denominator can be close to zero. A window is stationary if no joint differs from its starting angle by more than 1° over all five steps. For moving gripper events I distinguish a change in the correct direction from one that also exceeds 1°. The latter is a diagnostic of amplitude. Physical acceptance still requires contact and sustained lift.

## Selection rule

A fixed validation panel contains six randomly chosen windows per episode and all windows overlapping closure or release. This gives 54 anchors and 89 distinct windows after accounting for overlap. The four minimized errors are anchor joint MAE, anchor J6 MAE, the equal-weighted closure and release J6 MAE, and absolute stationary J6 drift on the anchors. Among nondominated checkpoints, the rule minimizes their weighted sum using 0.50, 0.15, 0.25 and 0.10. The earlier step wins a tie. Historical test and closed-loop results do not enter the decision.

The full validation set includes the 89 selection windows. It is a diagnostic panel for the selected candidates. Overlap between nearby windows limits the interpretation of frame-level statistics. The two historical release starts come from one episode.

## Training results

[![Training losses and fixed-panel validation errors](figures/training.png)](figures/training.svg)

| Run | Updates | Draws | Unique | Selected step | Score (°) | Panel MAE (°) |
|---|---:|---:|---:|---:|---:|---:|
| A, absolute | 1,137 | 4,545 | 1,515 | 1,137 | 2.713 | 1.679 |
| B, displacement | 1,137 | 4,545 | 1,515 | 1,137 | 1.753 | 0.862 |
| C, displacement with event resampling | 1,137 | 4,545 | 1,515 | 1,137 | 1.730 | 0.835 |

C inherited B’s first 379 updates, including the optimizer, schedule and random states. All three runs reached 100% distinct-window coverage. Reuse of a window counts toward exposure only. The 0.023° difference in validation score between B and C is small. I locked C before running the historical evaluation or simulated rollouts.

**Connector pilot.** The action expert contains 98,245,840 of the 450,046,176 parameters. Adding `model.vlm_with_expert.vlm.model.connector.modality_projection.proj.weight` increased the trainable count to 110,042,320. Across all five updates the projection gradient norm ranged from 5.13 to 14.73 and the largest absolute parameter change per update was at least 2.00 × 10⁻⁵. Both arms saw the same 20 examples. Their initial loss differed by 1.2 × 10⁻⁷. After five updates the panel MAE was 1.815° with the connector and 1.856° with the expert alone. This verifies the update path. I did not use D to select the main policy.

These five updates took 72.2 s with the connector and 5.3 s with the cached expert-only path. D used microbatches of one and rebuilt the visual features. B reused A’s frozen features. These times describe the two local execution paths. Process peak resident memory was 4,115 MiB for D and 4,184 MiB in the shared A/B process.

## Locked validation comparison

The 604 windows come from the same nine validation episodes. The table reports six-joint absolute error in degrees and signed J6 movement at the fifth step. Increasing J6 opens the fingers. The last three columns refer to the model's predicted change from the **observed** current angle.

| Prediction | All 604 | Moving 415 | J6 on 189 stationary | J6 on 16 closure | J6 on 22 release |
|---|---:|---:|---:|---:|---:|
| Hold | 0.624 | 0.902 | 0.00 | 0.00 | 0.00 |
| R4C | 3.557 | 3.395 | −8.49 | −13.21 | −5.42 |
| R4F | 3.247 | 3.142 | −5.82 | −10.19 | −1.11 |
| A | 1.653 | 1.800 | −1.02 | −1.14 | +1.35 |
| B | 0.890 | 1.105 | +0.10 | +0.05 | +4.45 |
| C | 0.900 | 1.127 | +0.47 | −0.47 | +7.13 |

The measured displacement was **−10.07° at closure and +9.43° at release**. R4C moved in the closing direction on all 16 closure windows but also tended to close at rest and during release. C recovered the opening direction on all 22 release examples, yet only three of its 16 closure predictions exceeded 1° in the correct direction. The small stationary mean can hide offsetting errors.

On moving windows, B projected 0.245 of the observed movement onto the demonstrated direction. Its total amplitude ratio was 0.674. These quantities differ because the model also moved in other directions. Relative to holding still, B and C reduced pooled squared error by 3.6% and 1.9%. Both 95% intervals from 10,000 resamples of complete episodes included zero. The hold baseline still had the lowest mean **absolute** error, even on the moving subset.

[![Movement errors and episode-level comparisons to a fixed pose](figures/motion.png)](figures/motion.svg)

B had lower mean absolute error than A in all nine validation episodes. The mean paired difference, weighting episodes equally, was −0.714° (95% bootstrap interval −0.874 to −0.572°). C was lower than B in four episodes. Its mean difference of +0.034° (−0.016 to +0.083°) gives little evidence for an overall error advantage from event resampling. The preselected checkpoint remains C.

[Motion decomposition](motion.csv) · [Episode sums](motion-blocks.csv) · [Recompute ratios and intervals](motion.py)

### Historical diagnostic and premature closure

A premature prediction here means that the forecast J6 angle after five steps is more than 5° closer to the closed position than the current pose, with the entire horizon ending before the estimated onset of closure. This indicator tracks a forecast on recorded observations. During rollouts, insufficient opening can still prevent a grasp.

| Model | Premature on validation | Premature on historical data | Historical joint MAE (°) | Historical J6 MAE (°) | Historical TCP error (mm) |
|---|---:|---:|---:|---:|---:|
| Hold | 0/422 | 0/184 | 0.643 | 1.004 | 14.51 |
| R4C | 156/422 | 113/184 | 7.175 | 14.411 | 36.39 |
| R4F | 155/422 | 109/184 | 6.692 | 12.130 | 34.36 |
| A | 21/422 | 73/184 | 2.411 | 4.676 | 29.20 |
| B | 1/422 | 0/184 | 1.127 | 1.251 | 23.32 |
| C | 2/422 | 0/184 | 1.087 | 1.275 | 22.19 |

The three historical episodes supply 226 overlapping windows. They have been examined before. TCP error is the mean Euclidean distance between the forward kinematics of predicted and recorded angles at corresponding steps. None of these models improved upon the hold baseline on this measure. In the [simulator](../M2-037/), A came closer to the ball than B or C by median closest distance, despite larger joint errors here. The task objective and the error metric rank policies differently.

[All stages and six axes](metrics.csv) · [Per-episode errors](blocks.csv) · [Paired contrasts](paired.csv)

[Configuration](config.json) · [Scales](scales.json) · [Weight hashes and trainable modules](checkpoints.json) · [Update log](training.csv) · [Selection panel](selection.csv) · [Per-pass exposure](epochs.csv)

[Screening and data lineage](../M2-035/) · [Closed-loop protocol](../M2-037/) · [Alternative window rules](../M2-038/) · [Portfolio](../../README.md)

[Experiment archive](../) · [Project documentation](../../docs/)
