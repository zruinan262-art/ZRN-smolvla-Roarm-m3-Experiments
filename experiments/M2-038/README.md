# M2-038 · Does the policy fail, or does the score change?

Two diagnostics separate a change in dynamics from a change in how a stored trajectory is counted. The first varies the simulator in [M2-037](../M2-037/). The second keeps all trajectories fixed. Neither changes the safety controller.

## Geometric feedback under four conditions

![Paired release results and placement changes](figures/release.svg)

All 18 simulated targets were shared across profiles. In every setting, a controller with privileged object positions completed 18 qualifying grasps. Placement varied across the same 18 scenes.

| Single setting changed from nominal | Settled in basket | Accepted placement | Gained / lost vs. nominal |
|---|---:|---:|---:|
| None | 17 | 9 | — |
| Simulated shoulder at 126.059 mm | 17 | 14 | 8 / 3 |
| Local pad friction at 0.8 | 18 | 11 | 3 / 1 |
| Integration and servo at 480 Hz | 18 | 12 | 3 / 0 |

The nominal settings were a 136 mm shoulder, effective friction of 1.0 and a 240 Hz servo. The shoulder experiment changed the simulated arm while retaining the planner's 136 mm reference. The 480 Hz experiment changed both contact integration and feedback frequency. The results cannot establish the true mounting height, paper friction or an optimal integration rate.

### Why did eight settled balls fail the release check?

[![One tick without a moving-finger force during transport](videos/gap.jpg)](videos/gap.mp4)

[Watch the force trace at 1/32 speed](videos/gap.mp4) · [Separation diagnostics](separation.csv) · [Paired outcomes](../M2-037/trials.csv)

The frozen evaluator anchors release to the end of the longest uninterrupted unsupported hold. In eight nominal cases, this interval ended during transfer, before the fingers opened. Qualifying contact resumed after one tick (4.17 ms). The largest displacement of the ball in finger coordinates over each gap ranged from 0.050 to 0.121 mm. All eight balls later settled in the basket. One additional trial failed to settle.

In scene 02 the recorded moving-finger force fell to zero at tick 2,763. The gripper was still closed and the center was 59.2 mm above its initial height. The controller began its release sequence 2.30 s later. The published outcome remains a successful grasp and failed placement. The phase name only locates the command for diagnosis. It never determines success.

### Did the ball lose all support from the missing finger?

The contact logger requires nonpositive signed separation. At all eight nominal breaks, Bullet still returned a normal impulse on the missing side. Separations were 0.00078–0.01140 mm and the equivalent normal forces ranged from 0.94 to 1.51 N. These are solver readings at an unusually small scale.

I checked the ball's change in momentum using the original velocity samples. In a tick with no external support, the measured change divided by the step duration, less the weight vector, should equal the net finger force. The table gives the Euclidean error before and after including the solver's normal and tangential impulses at positive separation. The study includes the first interrupted tick of every qualifying hold that resumed. The adjacent ticks are available for comparison.

| Setting | Interrupted holds | Median error using recorded force | Maximum error with additional impulses |
|---|---:|---:|---:|
| Nominal | 8 | 1.750 N | 0.78 µN or less |
| Inner friction 0.8 | 7 | 1.759 N | 0.74 µN or less |
| Shoulder at 126.059 mm | 3 | 1.666 N | 0.43 µN or less |
| 480 Hz | 6 | 1.500 N | 1.06 µN or less |

This post hoc check identifies a discrepancy between the logged contact criterion and the impulses reflected in the simulated motion. It does not establish how the real fingers behave at separation. I kept the original feedback, safety vetoes and scores. The camera and contact measurements needed to establish real slip remain unavailable.

[Velocity and force samples](../M2-037/balance.csv) · [Passive readout](../M2-037/balance.py) · [Independent arithmetic check](../M2-037/contact_check.py) · [Point distances](../M2-037/manifolds.csv)

### A large force on one finger

[![Moving-finger force and ball contact in scene 04](videos/impact.jpg)](videos/impact.mp4)

In the first grid block, the round-five C policy brought the TCP within 30.85 mm of the ball at E. At the force peak the gripper opening was only 2.47°. The simulated moving finger pressed against a supported ball, while the fixed finger contributed zero normal force. The peak was **43.97 N**. The maximum penetration of 0.599 mm exceeded the 0.5 mm contact limit. The absolute J6 reaction reached 0.656 N·m against a limit of 0.22 N·m. Both failed the unchanged evaluator. A table guard event occurred later.

[View 240 Hz samples in slow motion](videos/impact.mp4). This incident was selected to inspect an abnormal contact. The force is a solver output. No real contact force was measured.

## Recorded feedback and desk clearance

A separate comparison replays 36 human successes in a scene with estimated ball locations. The target sequence uses sampled feedback. The simulator holds through gaps and interpolates the servo reference at the observed cadence. I checked the 16,710 recorded states against both replays of every demonstration. For each height the simulator took 801,081 ticks, including 715 gap-hold ticks. Rounding the elapsed time to the nearest 240 Hz tick introduced at most 2.083 ms of error. Each control target agreed with an independent reconstruction to within 10⁻¹² rad. Removing all phase labels reproduced the physical scores for the 72 feedback replays, 72 geometric trials and one development run.

![Recorded geometry, proposed poses and executed poses at each threshold](figures/thresholds.svg)

For the raw poses, the diagnostic clips each convex finger component at a plane 10 mm behind its furthest tip. The fixed finger uses its local positive Z axis and the moving finger its local positive X axis. The cut boundary, proximal faces, housing, paper patches and other links retain the strict rule. Thresholds of 0 to 3 mm in 0.5 mm increments are numerical classifications. They have no measured material interpretation.

| 136 mm candidate | Samples | Strict violations | At 3 mm |
|---|---:|---:|---:|
| Recorded joint poses projected into the scene | 16,710 | 487 | 426 |
| Servo proposals before protection | 801,081 | 18,929 | 13,814 |
| Executed servo states | 801,081 | 0 | 0 |

The controller blocked 22,049 ticks in 160 runs of consecutive vetoes across 16 episodes. The guard includes clearance above the table. Rejected motions provide no table force measurement. Both the 136 mm and 126.059 mm replays yielded **0/36 accepted grasps**. The descriptive sweep cannot turn a rejected action into physical contact. Sustained intersections of at least 0.2 s remain flagged separately at every threshold. Recorded contacts with the real desk lack measured forces and depths.

[Threshold counts](thresholds.csv) · [Replay outcomes](replay.csv). The two pooled rows use identical feedback. Different shoulder settings do not increase the number of recorded episodes.

### Does a 3 mm threshold rescue a policy trial?

For each policy, 18 × 24 s at 240 Hz produced 103,680 attempted states and the same number of executed states. The independent evaluation counted potential geometric intersections at seven thresholds. The original guard still ran before the position was accepted.

| Policy | Attempts flagged at 0 mm | At 0.5 mm | At 1–3 mm | Vetoed servo ticks | Trials with a table veto |
|---|---:|---:|---:|---:|---:|
| R4C, R4F and A, each | 0 | 0 | 0 | 0 | 0 |
| B | 899 | 0 | 0 | 992 | 3 |
| C | 11,060 | 275 | 94 | 12,661 | 10 |

All 94 remaining C proposals involved geometry outside the tip-only allowance. A separate duration flag for sustained proposals remained in one B trial and five C trials. There were **zero executed table intersections** under the strict rule. No change in grasp count followed from reclassifying proposed poses. Proposed intersections provide no force measurement.

[Policy threshold sweep](policy-clearance.csv) · [Executed trial diagnostics](../M2-037/diagnostics.csv)

## What can a 24-second trial measure?

I separated finger opening from descent. In a geometry sweep with the center of a 45 mm sphere at (12.9, 0, 104) mm in the fixed finger frame, **47°** was the first whole J6 degree with positive conservative clearance on both sides. The bounds were 0.20 and 0.41 mm. Other positions may admit the sphere at smaller angles. The other reference is TCP height at or below 72.5 mm, a necessary vertical condition for reaching within 50 mm of the stationary ball center at 22.5 mm. Horizontal alignment and contact require separate evidence.

Of the 23 successful training-source recordings, 20 reached this opening in the first 24 seconds, 19 reached the reference height and 15 met both conditions at the same sample. Only one showed a subsequent decrease of at least 5° from its running maximum after reaching 47° in that period. All 23 showed that change over their full recordings. This check uses recorded joint feedback at about 5 Hz from the first valid sample. The [timing comparison](approach.csv) distinguishes the two human cohorts. Natural start poses and timing vary. No physical score depends on these thresholds.

### Did the model ask the gripper to open?

Every rollout started at a J6 opening of 1.32°. For each one-second query that began at or below 10°, I counted a requested opening if the last raw target exceeded the current angle by more than 5°. I applied the same test to the executed endpoint. These are repeated decisions within a trial, so the counts describe behavior and cannot estimate independent success probabilities.

| Policy | Queries starting near closed | Requested opening | Executed opening | Trials reaching 47° | Median peak opening |
|---|---:|---:|---:|---:|---:|
| R4C | 35 | 21 | 21 | 16/18 | 57.8° |
| R4F | 28 | 21 | 21 | 14/18 | 53.9° |
| A | 128 | 10 | 10 | 4/18 | 42.5° |
| B | 381 | 8 | 8 | 1/18 | 7.3° |
| C | 418 | 2 | 1 | 0/18 | 4.7° |

In 16 of 18 C trials, the TCP descended below the height reference. No C trial reached the opening reference. The missing opening is already visible in raw policy outputs. Removing the table veto would leave this upstream problem unresolved. R4C and R4F opened much more often but failed to align the gripper.

[Query summaries](open-execution.csv) · [Opening and descent](approach.csv) · [Pre-contact errors](../M2-037/alignment.csv)

### Was the hand closing early or never opening?

I aligned the raw J6 targets with the [closest approach before contact](../M2-037/alignment.csv). A target counts once its 200 ms interval has begun. If the nearest time falls on a boundary, the interval ending there is the last one included. Each row covers 18 trials. The first three columns partition the trials by the first request for at least 47°. The final column shows the angle attained at the nearest instant.

| Policy | Requested by closest approach | First requested later | Never requested | Still at or above 47° |
|---|---:|---:|---:|---:|
| R4C | 16 | 0 | 2 | 7 |
| R4F | 11 | 3 | 4 | 10 |
| A | 3 | 1 | 14 | 0 |
| B | 0 | 1 | 17 | 0 |
| C | 0 | 0 | 18 | 0 |

In **51 of 54 round-five trials**, the raw targets had never reached the reference by closest approach. In the remaining three, the gripper opened and narrowed again. Across all 90 trials, raw targets, bounded interpolation and executed J6 agreed on whether the reference was ever reached by that time. No table intervention preceded the nearest point in the 54 round-five trials. Adjusting the guard alone cannot account for this opening pattern.

Use [opening.py](opening.py) with the [simulated targets](../M2-037/simulated_commands.csv) to check the timing counts. Rechecking the intervening actuator states requires [physics replay](../M2-037/README.md).

### Did the training windows include opening from a nearly closed pose?

The first six rollouts suggested a second failure mode alongside premature closure. A controller can descend without opening first. I examined windows that ended by the start of the main closure and began at J6 ≤10°. I counted an opening when J6 increased by more than 5° over the next five steps. The thresholds describe this diagnostic only.

| Training inputs | Low-opening windows | Opening events | Episodes with an event |
|---|---:|---:|---:|
| R2, used for training | 336 | 30 | 9 of 23 |
| R2Q, inspected after selection | 1,050 | 101 | 23 of 23 |

All 71 additional opening windows had usable current images and five valid future joint transitions. Each lacked at least one **later** camera pair. R2Q expands the number of episodes contributing this action, while the prevalence among low-opening windows changes little (8.9% to 9.6%). Over 4,545 draws per policy, A and B each saw 90 such positive examples including repeats. C saw 64. Greater exposure to closure and release came with less exposure to the start of opening.

A separate [grid-only audit](grid-events.csv) required at least one opening window, one correctly directed closure window and one correctly directed release window from the same training episode. Closure and release each required a change exceeding 1° in the intended direction. Only **1 of 17** screened grid episodes supplied all three under R2. All 17 did under R2Q. These counts describe supervision availability. They cannot establish the performance of a policy trained on R2Q.

[Window counts and exposure](open-support.csv) · [Check this diagnostic](opening.py)

### Can the policy tell when to start opening?

[![Opening contrasts in recordings and peak opening during rollouts](figures/opening.png)](figures/opening.svg)

I paired 37 recorded opening windows with earlier holds in the same validation episodes. All started at J6 ≤10°. Each opening exceeded 5° at the fifth step. The paired control stayed within 1° throughout. Both inputs used the same noise draw. Counts are out of 37 pairs from nine episodes.

| Source | Opening Δ (°) | Hold Δ (°) | Open >5° | Hold >5° | Opening > hold |
| --- | ---: | ---: | ---: | ---: | ---: |
| measured | 12.09 | 0.01 | 37 | 0 | 37 |
| hold | 0.00 | 0.00 | 0 | 0 | 0 |
| R4C | 17.41 | 14.29 | 34 | 33 | 30 |
| R4F | 19.64 | 17.01 | 37 | 36 | 28 |
| A | 2.52 | 1.64 | 8 | 3 | 26 |
| B | 3.30 | 1.54 | 9 | 4 | 27 |
| C | 1.95 | 0.72 | 6 | 1 | 26 |

R4C crossed the 5° threshold in 34 opening examples and in 33 paired holds. C crossed it in only one hold, with a corresponding drop to six detected openings. This trade-off matters when the arm starts with nearly closed fingers.

The final column counts predictions of a larger increase for the opening input. Both columns of mean changes refer to the fifth step. This comparison does not isolate intention. The arm moved between the two observations. The median absolute difference in J4 was 13.27°.

[All contrasts](onset-summary.csv) · [Episode summaries](onset-episodes.csv)

## Which image is actually required by a five-step policy?

In a separate screening experiment **R2Q** holds the current dual-view observation fixed and tests the five future targets using only their six-axis feedback. All five measured transitions must meet the request and receipt timing, range, continuity, retry and episode checks. No target image is fed into the policy. A future slot without a valid pair cannot become an input. This change concerns supervised sample eligibility only. The main training groups all retain the original R2 rules.

| Training candidates after masks | R2 | R2Q |
|---|---:|---:|
| Five-step starts | 1,515 | 6,621 |
| Distinct transitions they cover | 2,983 | 9,031 |
| Closure starts / episodes | 51 / 10 | 219 / 23 |
| Release starts / episodes | 44 / 11 | 191 / 23 |

Among the 5,106 additional starts, 5,078 lacked at least one later camera pair and 28 failed only a later camera interval. Reserving 5 ms before feedback receipt still leaves 5,888 R2Q training windows. This is a diagnostic of data availability. New training would be required to test the effect on control. Neither rule verifies image delivery at deployment.

[Counts by phase and timing reserve](target-counts.csv) · [Current pair and target checks](../M2-035/causal.py)

### Does more material help at a fixed sample count?

I held the 604 original validation queries constant and used six-joint RMS distance to the nearest training pose. For a size-matched comparison I drew 200 subsets of R2Q without replacement, preserving the R2 window count in **each** training episode. The middle row gives medians across these draws. The subsets share data and do not represent independent trials.

| Training state dictionary | Starts | Queries within 5° | Within 5° in at least two episodes | Median nearest distance |
|---|---:|---:|---:|---:|
| R2 | 1,515 | 319 | 127 | 4.85° |
| R2Q, size matched | 1,515 | 362 | 151 | 4.49° |
| R2Q, complete | 6,621 | 394 | 176 | 4.31° |

The full R2Q dictionary covers all J6 values in this validation panel, compared with 86 outside the R2 range. Both still miss 44 J4 queries. A change in the timing rule alters which states are available even when example counts match. The effect on learned actions requires retraining.

[Availability and draw quantiles](availability.csv) · [Starting-state support study](../M2-035/coverage.csv)

### Do the closure and release findings survive a larger event sample?

The original validation set contained 38 starts during active closure or release. R2Q added 114 eligible starts from the same nine validation episodes. All five policies and the hold baseline used exactly the same 152 starts. Measured J6 changed by more than 1° in the corresponding direction over the five steps. The measured mean changes were −8.81° and +8.97°. Weights and checkpoint choices stayed fixed.

| Method | Event | Right sign | Right sign and >1° | Mean predicted change (°) | J6 MAE (°) |
| --- | ---: | ---: | ---: | ---: | ---: |
| hold | close | 0/77 | 0/77 | 0.00 | 5.18 |
| hold | release | 0/75 | 0/75 | 0.00 | 5.38 |
| R4C | close | 57/77 | 54/77 | −8.29 | 7.35 |
| R4C | release | 18/75 | 13/75 | −3.95 | 8.84 |
| R4F | close | 61/77 | 59/77 | −6.02 | 5.86 |
| R4F | release | 45/75 | 30/75 | −0.11 | 6.18 |
| A | close | 51/77 | 37/77 | −1.30 | 4.92 |
| A | release | 52/75 | 40/75 | 0.89 | 5.20 |
| B | close | 52/77 | 9/77 | −0.33 | 5.12 |
| B | release | 68/75 | 39/75 | 3.29 | 4.09 |
| C | close | 49/77 | 16/77 | −0.91 | 5.03 |
| C | release | 74/75 | 68/75 | 6.79 | 3.25 |

Sign and change use the fifth target relative to the current angle. MAE averages all five J6 targets. A zero change contributes no directional hit.

**Paired differences by episode.** Windows overlap. I calculated J6 MAE within each episode first and weighted episodes equally. Each row subtracts the second method from the first. A negative difference favors the first method. The percentile intervals resample whole paired episodes 10,000 times with seed 8038.

| Comparison | Event | First lower | Difference (°) | 95% interval (°) |
| --- | ---: | ---: | ---: | ---: |
| B minus A | close | 4/9 | 0.102 | [−0.249, 0.490] |
| C minus B | close | 3/9 | −0.069 | [−0.396, 0.180] |
| C minus hold | close | 5/9 | −0.139 | [−0.716, 0.332] |
| C minus R4C | close | 5/9 | −1.930 | [−3.835, −0.330] |
| B minus A | release | 9/9 | −1.041 | [−1.836, −0.443] |
| C minus B | release | 9/9 | −0.861 | [−1.061, −0.654] |
| C minus hold | release | 9/9 | −2.084 | [−2.593, −1.595] |
| C minus R4C | release | 9/9 | −5.397 | [−7.336, −3.646] |

C reduced J6 error during release relative to B in every episode. Its estimated improvement during closure was small and uncertain. On average, C predicted about one tenth of the observed closing amplitude. Estimating the correct direction alone misses that deficit.

These intervals quantify variation across the observed episodes. They omit retraining variance and do not adjust for multiple comparisons. All checks used validation recordings already examined in this study.

[Event results](event-metrics.csv) · [Per-episode counts](event-blocks.csv) · [Recompute](probes.py)

## Does distance to a demonstration predict failure?

![Distances before failure and closure onset, with and without phase matching](figures/peers.svg)

I matched each of 21 failed teleoperation attempts to a success in the same grid cell and recording group. Some failures share a successful reference, leaving 13 reference blocks. Both members of a pair are compared to the same training examples after removing the reference episode. This prevents trivial matches to the successful trajectory itself.

For each frame I found the closest training pose by the root mean square of six joint-angle differences. Within the two seconds before an event, I took the median over frames, subtracted the matched reference value, then took the median within each reference block. The numbers below summarize the block medians.

| Event anchor | Attempts | Reference blocks | Paired difference | With phase filtering |
|---|---:|---:|---:|---:|
| Observed failure | 21 | 13 | −0.66° | −0.18° across 9 blocks |
| Onset of closure | 16 | 11 | +3.57° | −0.96° across 11 blocks |

Near closure, 8 of 11 blocks had a larger distance for the failed attempts. Restricting neighbors to the same estimated task phase reversed the median difference. Ambiguous phases removed ten pairs in the first row. A successful reference with an unusual wrist rotation produced the most negative contrast. Dropping any one reference in turn left the unfiltered median between +2.29° and +3.98° before closure.

These observations do not support a general failure alarm based only on distances in joint space. Motion stage and finger position relative to the ball merit separate tests. The operator-defined outcome, inferred phase boundaries and shared references limit inference.

[Reference blocks](peers.csv) · [Sensitivity to excluding the uncertain release](peers-summary.csv) · [Recalculate and plot](peers.py)

### When does a policy leave familiar joint states?

I measured the distance to the closest training pose at the initial state and 120 executed endpoints in each 24 s simulation. An excursion requires three consecutive distances above 10° RMS. A return requires a subsequent observation within 5°. Both thresholds are descriptive. The analysis uses the same round-five R2 reference set for all models, including the two from round four.

| Model | Excursions / 18 | Median onset among excursions | Returned | Confirmed by closest approach | Within 5° at closest approach |
|---|---:|---:|---:|---:|---:|
| R4C | 4 | 3.7 s | 4/4 | 4 | 9/18 |
| R4F | 4 | 3.7 s | 4/4 | 4 | 9/18 |
| A | 5 | 18.6 s | 0/5 | 2 | 3/18 |
| B | 10 | 14.4 s | 0/10 | 4 | 9/18 |
| C | 7 | 15.6 s | 0/7 | 0 | 11/18 |

Closest approach uses the [pre-contact gripper reference](../M2-037/), sampled at the latest 5 Hz boundary at or before the closest integration tick. Confirmation requires all three observations by that time. C reached this point without a confirmed excursion in every trial, and still failed to place the ball between the fingers. These joint distances cannot by themselves identify the cause of the failed approaches.

Changing only the reference set to R2Q reduced the number of excursions to 3 for A and 9 for B, with 7 for C. All executed paths are identical across this comparison. A return to the 5° neighborhood says nothing about success, and absence of return is censored at 24 s.

[Distances for simulated trajectories](distances.csv) · [Thresholds and episode counts](support.csv) · [Recalculate](support.py)

## What changes in the synthetic camera views?

I rendered both cameras at 432 recorded joint poses before closure in nine validation episodes. Each rendering used a static ball location estimated from other training demonstrations. The real front view occupied 203 rows in a 256 × 256 input, the legacy renderer 204. I compared only their common area. Both wrist inputs occupied 144 rows.

| View | Red component in both images | Median centroid separation | Median horizontal shift | Median vertical shift |
|---|---:|---:|---:|---:|
| Front | 420 / 432 | 8.55 px | −6.58 px | +4.55 px |
| Wrist | 277 / 432 | 24.09 px | −20.86 px | +12.32 px |

The shifts are rendered minus recorded pixels, with positive directions right and down. The median wrist shift was leftward in all nine episodes. The proxy is the largest red component of at least 12 pixels in each image. It is affected by occlusion and lighting. Differences in the assumed object location, camera transform and robot geometry can all move the centroid. This comparison cannot identify a calibration correction.

[Image statistics and visibility counts](views.csv)

### What changes when just one image is rendered?

For each of nine validation episodes, I selected three recorded observations before closure. I replaced the front view, wrist view or both with the corresponding render. The prompt, measured angles, checkpoint, noise draw and five targets stayed fixed. Each row compares the substitution with both original images.

| Model | Replaced | Output shift (°) | J6 shift (°) | MAE change (°), 95% interval |
| --- | ---: | ---: | ---: | ---: |
| A | front | 0.944 | 0.809 | 0.135 [−0.036, 0.300] |
| A | wrist | 0.558 | 1.301 | 0.095 [0.007, 0.180] |
| A | both | 1.150 | 1.700 | 0.227 [0.053, 0.413] |
| B | front | 0.474 | 0.621 | 0.031 [−0.075, 0.128] |
| B | wrist | 0.305 | 0.654 | 0.017 [−0.116, 0.164] |
| B | both | 0.541 | 0.884 | 0.040 [−0.099, 0.178] |
| C | front | 0.443 | 0.693 | 0.025 [−0.112, 0.176] |
| C | wrist | 0.272 | 0.598 | 0.036 [−0.096, 0.202] |
| C | both | 0.444 | 0.772 | 0.072 [−0.035, 0.239] |

Replacing the wrist image changed A's J6 outputs more than replacing the front image, while the mean shift across all six joints followed the opposite pattern. The intervals for all three changes in C's prediction error include zero. This test provides limited evidence about the value of either camera for grasping.

Output shift is the mean absolute change in the predictions over five steps. Error change is signed, so positive values mean larger errors. The intervals resample the nine paired episodes 10,000 times. The renderer changes appearance and geometry together. A one-camera substitution can make the two views disagree. These are sensitivity checks on frozen models, with no retraining or feedback.

[Image interventions](view-response.csv) · [Episode means](view-blocks.csv) · [Crossed target positions](view-factors.csv)

For a separate test, I crossed the two synthetic images in the [±20 mm position probes](../M2-037/response.csv). I varied one view while holding the other fixed at each endpoint and averaged the two contrasts for that view. Dividing by 40 mm gives the two contributions to the original TCP response ratio. They sum to the matched-view response by construction. When both wrist images are identical, the wrist contrast is zero by construction as well.

### Initiating motion versus continuing it

[![Detection rates before and during active motion](figures/timing.png)](figures/timing.svg)

A simple extrapolator repeats the previous measured joint displacement at each future step. The comparison uses 602 original validation windows with a valid preceding state. It had access to one extra state. None of these extrapolated targets drove the arm.

The last four columns use a separate event subset. The measured fifth-step change must exceed 5° in the event direction. A cue means the preceding interval already showed more than 1° of motion in that direction. A hit requires a predicted change above 5° in that direction.

| Predictor | Joint MAE (°) | Close, no cue | Close, cue | Release, no cue | Release, cue |
| --- | ---: | ---: | ---: | ---: | ---: |
| hold | 0.625 | 0/25 | 0/35 | 0/24 | 0/34 |
| velocity | 0.506 | 0/25 | 35/35 | 0/24 | 34/34 |
| R4C | 3.564 | 11/25 | 19/35 | 1/24 | 0/34 |
| R4F | 3.253 | 13/25 | 16/35 | 1/24 | 0/34 |
| A | 1.656 | 1/25 | 1/35 | 0/24 | 0/34 |
| B | 0.892 | 0/25 | 2/35 | 5/24 | 10/34 |
| C | 0.901 | 2/25 | 3/35 | 18/24 | 27/34 |

Without a clear preceding cue, C exceeded the threshold in 18 of 24 releases and only 2 of 25 closures. The velocity baseline had a smaller joint MAE than the learned policies but missed every such onset.

For the constant-velocity rule, five times the previous displacement exceeds 5° exactly when that cue is present. Its split scores follow from the definition. The learned policies received the current state alone, alongside the images and task. The comparison separates the two timing conditions and suggests a controlled test of short observation histories.

[Forecasts by phase](trend.csv) · [Episode means](trend-blocks.csv)

## How much can frequent updates reduce prediction error?

I restricted this offline check to 201 validation starts with five consecutive valid forecast origins. For each period I stitched predictions for the same five target times. At the start of each segment, the policy observed the recorded state and pictures available at that time. For example, a three-step period uses the first three predictions at the initial state and two more at the recorded third state. Each query starts at the state reached by the human operator.

| Steps per observation | Hold | R4C | R4F | A | B | C |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.208 | 3.505 | 3.163 | 1.267 | 0.381 | 0.377 |
| 2 | 0.289 | 3.638 | 3.277 | 1.365 | 0.463 | 0.459 |
| 3 | 0.371 | 3.755 | 3.382 | 1.472 | 0.558 | 0.555 |
| 5 | 0.615 | 4.182 | 3.750 | 1.769 | 0.825 | 0.818 |

Values are six-joint MAE in degrees. Shortening the period from five to one reduced C’s error by 0.441°, while the matched hold baseline improved by 0.407°. Every schedule benefits from receiving fresh expert observations. This comparison cannot tell us how often a policy corrects its own mistakes. Only three closure and six release windows met this continuity requirement.

[Update periods](periods.csv) · [Nine episode blocks](period-blocks.csv) · [Recompute](probes.py)

## Can the policy run at the simulated rate on this CPU?

I measured one dual-view query at a time, including input preparation and conversion of network output into absolute targets. Each policy ran one warm-up and nine timed calls on five CPU threads, one per validation episode. No feature cache served these calls. The timings exclude rendering, hardware communication and model loading.

| Model | Median (s) | P95 (s) | Calls above 1 s |
| --- | ---: | ---: | ---: |
| R4C | 3.171 | 3.300 | 9/9 |
| R4F | 3.189 | 3.271 | 9/9 |
| A | 3.230 | 3.447 | 9/9 |
| B | 3.223 | 3.260 | 9/9 |
| C | 3.175 | 3.227 | 9/9 |

The maximum absolute difference from the fixed offline comparison across all 50 calls was 5.36e-07 rad. Each five-step block spans one second of simulated motion. The simulator waits for the prediction and advances on its own clock. These measurements establish performance in simulated time. Real-time deployment remains untested. With nine timed observations per model, the upper quantiles are descriptive.

[Timings](timings.csv) · [Latency summary](latency.csv)

## Recheck the counts

```sh
python3 sensitivity.py
python3 sensitivity.py --plot
python3 peers.py --plot
python3 support.py
python3 opening.py --plot
python3 probes.py --plot
```

The script verifies the individual gate decisions and paired changes, then checks that tolerances cannot promote a grasp. Plotting needs Matplotlib and the figure style in [M2-035](../M2-035/figures.py). [CPU instructions](../M2-037/README.md) describe how to rerun the geometry experiment. Replaying the physical recordings requires the withheld feedback and scene construction inputs.

[Experiment archive](../) · [Project documentation](../../docs/)
