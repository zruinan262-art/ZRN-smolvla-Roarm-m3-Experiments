# M2-037 · From joint targets to contact

A policy can move closer to an object and still fail to grasp it. This experiment separates reaching, bilateral contact, unsupported lift, sustained holding, release and placement. The reference arm uses simplified servo dynamics. Bullet integrates the free ball under gravity and resolves contact.

[Geometric controller simulation](videos/geometry.mp4) · [Scenes](scenes.json) · [Per-trial results](trials.csv) · [Release and clearance study](../M2-038/)

### Watch the same simulated scene

[Round four vs. round five](videos/rounds.mp4) · [Absolute vs. displacement](videos/absolute-delta.mp4) · [One-finger contact](videos/best-model.mp4) · [Video hashes and checkpoint IDs](videos/manifest.csv)

The three policy videos use the same seed and starting pose in scene 10, cell E. They show the 24 s trials at natural speed. B approached to 28.46 mm and touched the ball without a safety veto. The closest point of the TCP path occurred at 14.2 s. It did not secure the ball. The displayed trial was chosen after evaluation to illustrate a failure. All denominators below include every assigned scene.

## Paired experiment

The primary condition uses a 45 mm ball weighing 25 g, a 136 mm shoulder reference and 0.3 mm contact layers. The assumed effective friction is 1.0 at the inner paper–ball interface. Stiffness is 12,000 N/m and damping is 10 N·s/m. The nominal solver and servo run at 240 Hz with additional free-flight refinement. Material properties, installed height and camera transforms remain uncertain.

The six approximate tabletop targets A–F come from training episodes only. For each cell, the center estimate is the median planar projection of a fixed gripper reference at closure. Three paired offsets per cell are drawn within ±5 mm on each axis. These 18 conditions test simulated perturbations around familiar locations. The original physical XY coordinates were unavailable. The condition indices and seeds are shared across controllers. One separate development case is excluded.

- **Geometric feedback** observes the simulated ball and basket positions. It aligns the gripper and regulates contact using feedback. All 18 nominal scenes passed the grasp gate and 9 passed the placement gate. A separate check using the portable code below matched the recorded gates and numerical checks in all 72 geometric runs across four settings.
- **Independent policy** observes two current synthetic RGB views, six measured simulation angles and one fixed instruction. No target coordinate, future observation or geometric fallback is available to the model. At 5 Hz, a five-step chunk covers one second. Every target passes through the common limit, velocity and collision checks. A rejected proposal remains a safety event.
- **Recorded feedback replay** drives the servo using recorded poses and relative sample times. In these runs, the XY proxy excludes the episode being replayed. All 36 nominal replays failed at least one required grasp or safety check. The command, pose and feedback records stay private. See [grouped results](../M2-038/replay.csv).

## What counts as success?

| Indicator | Observed requirement |
|---|---|
| Approach | Minimum TCP-to-ball distance of at most 50 mm |
| Between fingers | Ball center projects within both finite pad regions |
| Bilateral contact | Contact flags on both fingers with each normal force above 1 mN |
| Stable contact | At least 0.4 s of uninterrupted bilateral contact |
| Lift | Bilateral contact, no external support and a rise of at least 20 mm |
| Accepted grasp | Active closure, TCP lift and a qualifying unsupported interval of at least 2 s, with all veto checks passed |
| Accepted placement | Grasp, transfer above the basket, opening at separation, a final second at rest inside the basket, the earlier placement gate and all safety checks |

The indicators are individually measured. A projected location is a diagnostic proxy. The [controller-independent evaluator](../../examples/minimal_physics_grasp/evaluate.py) determines acceptance directly. Its decision is unaffected by the phase name. A physical event can occur in a rejected run. For example, the recorded replays include one nominal hold that passed the physical check but failed the table and torque checks. The table veto remains active in the [0–3 mm diagnostic sweep](../M2-038/README.md).

## Does a better approach produce a grasp?

[![Approach, contact, grasp and individual closest distances](figures/paired.png)](figures/paired.svg)

Each controller faced the same 18 scenes. Counts below are numbers of trials. The distance is the median of the minimum TCP-to-ball distances over the entire executed trajectory. The guard column counts trials with at least one table intervention.

| Controller | Within 50 mm | Touched | Bilateral | Accepted grasp | Placed | Guard | Distance (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Geometry with true positions | 18 | 18 | 18 | 18 | 9 | 0 | 15.36 |
| R4C, dual view | 0 | 0 | 0 | 0 | 0 | 0 | 158.28 |
| R4F, resampled | 0 | 0 | 0 | 0 | 0 | 0 | 191.13 |
| A, absolute | 7 | 1 | 0 | 0 | 0 | 0 | 57.45 |
| B, displacement | 6 | 3 | 0 | 0 | 0 | 3 | 85.82 |
| C, resampled displacement | 6 | 4 | 0 | 0 | 0 | 10 | 90.49 |

Absolute targets in round five reduced the mean closest distance relative to R4C in every cell. The six cell-level paired reductions range from 41.91 to 130.47 mm and average 82.40 mm. Both the data and training budget changed across rounds. Within round five the displacement policies had larger mean distances than A in four of the six cells. **Every learned-policy contact involved only the moving finger.** The ball never reached the finite region between the pads.

Each 0/18 grasp count has a descriptive 95% Wilson interval from 0 to 17.6%. Repeated perturbations within six cells limit broader inference. The 90 policy trials share scenes and cannot serve as 90 independent tests of one policy.

[Trial diagnostics](diagnostics.csv) · [Joint-limit audit](limits.csv) · [Recorded policy outputs in simulation](simulated_commands.csv)

### Pre-contact alignment

[![Gap to the initial ball center and simultaneous gripper opening by cell](figures/alignment.png)](figures/alignment.svg)

The table above uses the TCP and the moving ball. The heatmaps use a different point and a fixed target to isolate approach errors. I measured the distance between the initial ball center and a gripper reference at (12.9, 0, 104) mm in link 5. Each run contributes the closest instant before either finger first touched the ball. For a miss, the entire executed trajectory is eligible. The geometric controller explicitly targets this reference. Its submillimeter error reflects the simulated planner and servo, with no implication for hardware accuracy.

At these instants the median J6 angle was **15.3° for A, 1.2° for B and 2.1° for C**. All 54 round-five angles were below the [47° clearance reference](../M2-038/). The median vertical errors were +35.7, +31.2 and +30.3 mm. B and C fell short along the base-to-target direction in 16 and 13 trials, respectively. No table intervention preceded the measured closest reference point. Adjusting how fingertip penetration is scored cannot address this earlier misalignment.

[Signed pre-contact errors](alignment.csv) · [Recompute from a simulated trace](alignment.py)

### Would opening the gripper be enough at the observed wrist poses?

The fixed finger gives a necessary alignment test that does not depend on J6. In the fixed link frame, the original two-pad criterion requires the ball center to satisfy **x ≥ −9.8 mm, |y| ≤ 13 mm and 82 ≤ z ≤ 109 mm**. I measured the shortest distance to this region at every 240 Hz tick. For a fixed orientation, this distance is a lower bound on the relative translation needed to pass the full projection test. An unbounded positive x makes the test deliberately permissive. Passing it alone cannot establish a grasp.

| Controller | Passed before contact | Passed at any time | Median minimum distance before contact (mm) |
|---|---:|---:|---:|
| Geometric reference | 18/18 | 18/18 | 0.00 |
| R4C | 0/18 | 0/18 | 123.47 |
| R4F | 0/18 | 0/18 | 170.57 |
| A | 0/18 | 0/18 | 38.64 |
| B | 0/18 | 1/18 | 40.43 |
| C | 2/18 | 3/18 | 31.89 |

I used the moving ball center, stopping before the first recorded finger contact or at the end for misses. Among the 19 round-five runs that reached within 50 mm, only **one** passed this one-sided test before contact. The median minimum distance for those 19 runs was 25.94 mm. In C's scene 11, the ball passed this projection test while still far from the fingers. Keeping the recorded wrist and ball positions fixed, changing J6 alone could not resolve the misses on the fixed side. A different J6 command in feedback could also change later poses and ball motion. This post hoc check does not simulate that intervention.

[Per-trial distances and coordinates](projection.csv) · [Check the projection](projection.py)

### Did each approach favor its own target?

[![Closest approach to the assigned center compared with the five alternatives](figures/targeting.png)](figures/targeting.svg)

For each executed path I measured the minimum 3D distance from the same gripper reference to each of the six initial centers in its perturbation block. The advantage is the mean of the other five distances minus the distance to the assigned center. An identical path for all six scenes gives zero mean advantage over a block. The final column repeats the comparison on a common prefix ending before any learned policy logged finger contact.

| Policy | Assigned center was closest | Mean advantage before contact | First 7.94 s |
|---|---:|---:|---:|
| R4C | 5/18 | 13.97 mm | 12.97 mm |
| R4F | 3/18 | 4.84 mm | 13.14 mm |
| A | 7/18 | 31.82 mm | 30.36 mm |
| B | 5/18 | 18.23 mm | 18.18 mm |
| C | 4/18 | 11.77 mm | 11.03 mm |

A favored the correct side of the workspace more consistently than the correct row. I exchanged the left and right targets within each row, then exchanged near and far targets within each column. Dividing each distance difference by the 3D separation of the two centers and averaging both directions gives **0.392** for left–right and **−0.003** for near–far. Six of six left–right pairs and five of nine near–far pairs had a positive difference. On the equal-length prefix those mean ratios were 0.335 and 0.029.

This exploratory comparison measures the executed paths. Scene-specific action noise, position and contact timing can all affect it. Distances to other centers describe the stored path only. The simulator never substituted those positions during the original trial. The accompanying CSV also reports how many of the 720 common relabelings of all three blocks had no greater mean distance. That ranking has no randomized-assignment interpretation.

[Six distances per path](target-distances.csv) · [Block and axis contrasts](targeting.csv) · [Recalculate](targeting.py)

### Does the first prediction change with position?

I reran the first decision at all 18 positions using the same noise draw at every position, then repeated this for two other draws. The starting joint angles, prompt and wrist pixels were identical. Only the global image varied by position. Reapplying the original scene-specific draws reproduced the recorded targets exactly at stored precision.

For each comparison, I divided the change in the fifth predicted TCP coordinate by the target displacement along that axis. The table reports the mean ratio **before command limits**, with positive contrasts in parentheses. A value near zero means little target-specific motion along that axis during the first predicted second.

| Policy | Near to far, X | Side to side, Y |
| --- | ---: | ---: |
| R4C | 0.0196 (23/27) | 0.0478 (18/18) |
| R4F | 0.0266 (26/27) | 0.0599 (18/18) |
| A | 0.0186 (27/27) | 0.1448 (18/18) |
| B | −0.0030 (16/27) | 0.0513 (18/18) |
| C | −0.0114 (11/27) | 0.0159 (15/18) |

The mean lateral displacement of the target was 181.57 mm. The corresponding mean displacement of the first forecast endpoint was 26.37 mm for A and 2.89 mm for C. Along X the target shifted by 104.46 mm on average, while A moved only 1.89 mm and C moved −1.20 mm. These small forward responses suggest testing depth cues separately from lateral localization.

The X comparison uses three columns per block. Y uses the two outer positions in each row. Contrasts share scenes and noise draws. Each position is an uncalibrated proxy and can also vary along the other axis. The [contrasts](grid-contrasts.csv) and [summaries](grid-response.csv) describe the first prediction only. They cannot determine how the policy would recover later.

### What the policy saw

I checked **2,160 actual decision inputs** across the 90 primary trials. The original dual renders matched the logged RGB arrays byte for byte. I then changed only the simulated ball's base color to the mean of its three channels in a separate render. Pose, shape, shading, camera and noise stayed fixed. A pixel counted if one channel changed by at least 8 on the 0–255 scale. The policy never received the color intervention.

[![Ball visibility by camera at the decision driving closest approach](figures/visibility.png)](figures/visibility.svg)

All 90 first queries showed the ball in the global view and none in the wrist view. At the decision driving the closest pre-contact gripper position, **both views** contained at least 12 ball-dependent pixels in 15/18 trials for A, 17/18 for B and 18/18 for C. The corresponding fourth-round counts were 10/18 for R4C and 7/18 for R4F. C still had both views in 18/18 at thresholds of 1 or 48 pixels. Both views passed all three thresholds on the last observation before each of the eight first contacts.

This rules out a missing ball image at those eight decisions under the synthetic camera model. It leaves open recognition, depth estimation, timing and the difference between real and rendered views. Each input drives a full second of motion. A finger can obscure the ball between decisions.

[Simulated pixel counts](visibility.csv) · [Recompute the counts by trial](visibility.py) · [Real and rendered images compared](../M2-038/README.md)

The [response probes](response.csv) shift the rendered target by ±20 mm along one horizontal axis at a time. Each pair uses identical current joints and flow noise. The ratio R is the difference in the fifth predicted TCP coordinate along the displaced axis divided by 40 mm, before command limits. A value of one indicates a response equal to the displacement.

| Model | Pose 0, X | Pose 0, Y | Pose 1, X | Pose 1, Y |
|---|---:|---:|---:|---:|
| R4C | 0.032 | 0.188 | 0.007 | 0.008 |
| R4F | 0.033 | 0.238 | 0.035 | −0.012 |
| A | 0.039 | 0.266 | 0.060 | 0.062 |
| B | 0.034 | 0.042 | 0.155 | 0.004 |
| C | 0.006 | 0.027 | −0.011 | −0.001 |

Each cell averages three noise seeds. The wrist input is unchanged in the first pose. C responded weakly in all four probes. Two poses cannot establish general visual insensitivity.

### Would more time have allowed a grasp?

I extended R4C and C to **60 s** on the first perturbation of all six positions. Both policies reached the full duration. Every extension matched the first 24 s of the original trial exactly, including the joint targets, flow seeds, servo commands and integration records. These are paired follow-ups on the same twelve trajectories.

| Policy | Within 50 mm at 24 s → 60 s | Median improvement in closest approach | Touched during extra 36 s | Two fingers |
|---|---:|---:|---:|---:|
| R4C | 0 → 0 | 4.67 mm | 0/6 | 0/6 |
| C | 2 → 2 | 0.00 mm | 1/6 | 0/6 |

C made contact again at E, with the moving finger alone. Its closest TCP distance there fell from 30.85 to 26.77 mm. In the extra 36 s, no C trajectory reached the [47° opening reference](../M2-038/README.md). The table guard intervened on 27,086 of the 51,840 additional 240 Hz steps across those six trials. Consecutive vetoed steps can belong to one event. At F the low-motion check triggered on the final query, so it did not shorten the observation period.

[Extended outcomes](extensions.csv) · [Prefix checks and differences](prefix.csv) · [Additional simulated targets](extended_commands.csv) · [Verification script](extensions.py)

### Does updating more often help in feedback?

I ran the selected checkpoint C on the first six scenes again. The policy still predicts five steps. This time the simulator executed only three before requesting a new prediction from the current rendered images and state. The two schedules have the same 24 s horizon, 120 commands and 5 Hz servo targets. The observation interval changes from 1.0 to 0.6 s.

| Executed targets | Queries per trial | Median nearest TCP (mm) | Within 50 mm | Touch | Both fingers | Grasp | Table guard |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 | 24 | 86.51 | 2/6 | 1/6 | 0/6 | 0/6 | 3/6 |
| 3 | 40 | 82.60 | 1/6 | 0/6 | 0/6 | 0/6 | 5/6 |

Each pair started with identical targets for the first three steps and identical states for the first 144 solver ticks. Noise seeds agreed at all eight common decision times. I regenerated all 240 new observation pairs and all 432 additional queries in the separate time-extension experiment. Their pixels matched the observation logs.

Although the group medians suggest a shorter distance, only two of the six matched scenes improved. The median of the six paired changes (three minus five) was +7.47 mm. More frequent feedback on this small sample yielded fewer touches and more interventions. These six conditions reuse the original scene set and were evaluated after selection. Each schedule runs in simulator time. The [CPU latency measurements](../M2-038/README.md) limit deployment at either interval.

[Paired comparison](replanning.csv) · [New simulated targets](three-step-commands.csv) · [Verify the dynamics](extensions.py)

## Which conclusions survive a change in the physical model?

I reintegrated the 90 sequences of 120 simulated joint targets, either with the original settings or with one change. At the original settings, all 90 runs reproduced the measured angles, ball positions, recorded normal and tangential finger forces and intervention flags. **These are repeated integrations of the same commands.** The policy never saw the altered scene.

| Setting | Within 50 mm | Touch | Bilateral | Table intervention | Largest recorded force |
|---|---:|---:|---:|---:|---:|
| Nominal | 19 | 8 | 0 | 13 | 123.3 N |
| Inner friction 0.8 | 19 | 8 | 0 | 13 | 123.3 N |
| Shoulder at 126.059 mm | 22 | 12 | 0 | 15 | 90.0 N |
| Integration and servo at 480 Hz | 19 | 7 | 0 | 13 | 229.1 N |

The table pools five different policies for paired numerical checks. Each column counts cases among the same 90 target sequences, except for the peak force. Changing the height led to both more touches and more table interventions. All settings yielded zero accepted grasps. The peak is the largest single-tick sum of normal force magnitudes on the two fingers against the ball. It is a simulated quantity that depends on the rate and solver.

[Per-command-sequence measurements](plant.csv) · [Breakdown by policy](plant-summary.csv) · [Check target hashes and totals](plant_summary.py)

### Why did friction have no measurable effect here?

[![Normal forces and impulses for eight target sequences](figures/contacts.png)](figures/contacts.svg)

I inspected the solver’s contact points for all eight policy–scene pairs with a nominal touch, then repeated the check at 480 Hz. **None of the 16 runs loaded the inner paper patches.** The geometric reference loaded them in all 18 nominal scenes. This explains why changing only the assumed inner friction had no effect on the measurements in these command replays. It says little about the importance of the physical tissue once the ball is actually between the fingers.

The original contact logger counts points at zero or negative separation. Bullet also returned normal impulses at positive separation. For example, B in scene 10 produced 0.0458 N·s of positive-separation normal impulse at 480 Hz and zero in the conventional log. The ball moved horizontally by 1.40 mm. The readout sums impulses over solver steps with no double counting of free-flight substeps. Hatching denotes the additional readout. It has no role in the scores.

The read-only observer reproduced all 34 stored joint, ball and contact arrays byte for byte. This check concerns the solver representation. The forces cannot serve as measurements of the physical gripper.

[Readouts](manifolds.csv) · [Observer](manifold.cpp) · [Grip and release timing](../M2-038/)

## Reintegrate the simulation

Use the requirements and mesh layout from [the CPU example](../../examples/minimal_physics_grasp/README.md). Run these commands in this directory.

```sh
python3 reproduce.py --case 0
python3 reproduce.py --all --profile all
```

The first command builds the local contact kernel and simulates one nominal scene. The second repeats all four settings for the geometric controller. Set `--out` to a new directory for traces. A match means agreement with the reference decisions, veto flags, rise and distance within 0.01 mm and hold duration within 0.1 ms. Numerical sensitivity can change results across builds. The actual horizon and safety decisions are in [trials.csv](trials.csv). No physical device is used.

### What the policy traces reproduce

The independent trials ran the networks in feedback. For each query the simulator rendered both cameras from the executed pose and the moving ball. The inference process took the two RGB arrays, the six current angles, the fixed prompt and a seeded noise draw. A separate audit checked the model and input signatures, target reconstruction, joint limit and speed checks, timing and integration. I first checked the initial, middle and final images in each trial. The visibility audit then regenerated all 2,160 image pairs and confirmed a byte match.

The public archive contains the resulting **simulated joint targets**. Replaying them checks contact dynamics, the servo and scoring. It cannot rerun the learned policy or test its response to a new image. The phone feedback, training images and model weights stay private. These targets have no hardware interface.

```sh
python3 analysis.py
python3 limits.py
python3 reproduce.py --model C --case 4 --out case-c04
python3 alignment.py --trace case-c04/nominal-C-04.npz
python3 projection.py --trace case-c04/nominal-C-04.npz
python3 targeting.py --trace case-c04/nominal-C-04.npz
python3 visibility.py
python3 plant.py --model C --case 4 --out plant-c04.csv
python3 plant_summary.py
python3 manifold.py --out point-observations.csv
python3 balance.py --out force-balance.csv
python3 contact_check.py --plot
python3 extensions.py --integrate
```

The analysis and limit checks read the exported tables. The commands for scene 04 integrate the dynamics, check pre-contact alignment and reuse the targets under four physical settings. The two observer scripts rebuild the solver with extra read-only calls. The contact check compares the published tables and draws the force figure. The last command rebuilds the extended trials and verifies their trajectory digests on the reference build. Use fresh output paths and compare the new CSV files with the packaged tables. To regenerate the comparison plots, run `python3 analysis.py --plot` and `python3 alignment.py --plot` with Matplotlib installed.

[Demonstrations](../M2-035/) · [Training](../M2-036/) · [Sensitivity](../M2-038/) · [Portfolio](../../README.md)

[Experiment archive](../) · [Project documentation](../../docs/)
