# From a demonstration to a physical test

[Overview](../../README.md) · [Hardware](../hardware/README.md) · [Evaluation protocol](../../experiments/M2-031/README.md)

## How to trace an experiment

| Stage | Question | Source |
|---|---|---|
| Recording | Do the views and joint readings describe the same moment? | [Camera timing](#dual-camera-data-collection) |
| Selection | How do missing frames affect the training and validation sets? | [Demonstration screening](../../experiments/M2-035/) |
| Conversion | How do observations become action targets? | [LeRobot conversion](../../experiments/M2-007/code/convert.py) |
| Training | When should the gripper open or hold its position? | [Round six](../../experiments/M2-039/) · [Round seven](../../experiments/M2-042/) |
| Evaluation | What distinguishes contact, unsupported lift and stable placement? | [Scoring audit](../../experiments/M2-031/audit.md) |

This repository provides summaries, selected code and analysis scripts. The raw demonstrations and R6 and R7 weights remain local.

[Contributions](#contributions) · [References](#references-and-acknowledgements) · [Experimental results](../results/)

## January 1 update

| Question | Evidence | Finding |
|---|---|---|
| Can the model tell when to open? | [M2-042](../../experiments/M2-042/) | Both rounds ranked 31/37 pairs correctly. Only 8 and 7 pairs respectively met both thresholds. |
| What if the fingers open wider? | [M2-043](../../experiments/M2-043/) | Fourfold gain made opening more common. The same two positions reached the 50 mm region. |
| Why does the arm path change? | [M2-044](../../experiments/M2-044/) | Restoring J6 beat restoring the wrist view in 47/48 comparisons at three seconds. |
| How fresh are the observations? | [CAL-001](../../experiments/CAL-001/) | 177 of 300 replies had two recent images. |
| What would the first step do? | [LELAB-006](../../experiments/LELAB-006/) | The example predicts 16.5 mm of downward travel. The arm remained stationary. |

## December 28 update

| Question | Evidence | Finding |
|---|---|---|
| Do two recent camera frames arrive with every reply? | [M2-040 · Static observations](../../experiments/M2-040/) | The wrist image was too old in 14 of 26 observations. |
| Can the policy produce a new chunk every 200 ms? | [M2-041 · CPU and GPU comparison](../../experiments/M2-041/) | The fastest 30-call configuration had a 237 ms 95th percentile. |
| What does a joint-limit check miss? | [LELAB-001 through 005 · RoArm Lab](../../experiments/LELAB-005/) | All 383 EP-067 predictions stayed within the nominal joint ranges. In 22 windows the sampled arm geometry reached or crossed the nominal plane. |

The three checks use different inputs and denominators. No autonomous hardware grasp was attempted. The [offline audit](../../experiments/LELAB-005/verify.py) recomputes the comparison from public aggregates.

## December 27 update

[Round six](../../experiments/M2-039/) covers the six paired ball trials, validation checkpoints and shoulder drift. The [custom LIBERO study](../../experiments/ROARM_LIBERO_001/) documents a separate cube task and the limits of wrist camera alignment. The [research plan](../research-plan/) separates these results from proposed experiments.

## ROS 2 and robot control

[![RViz planning scene and object detections](planning.jpg)](../demos/Demo_V1.mp4)

Demo V1 at 136 s shows the ROS 2 and MoveIt 2 simulation in RViz. Here the planner has an explicit scene representation. The later standalone policy has to choose joint targets from images, joint feedback and an instruction.

## Dual-camera data collection

[![Paired global and wrist observations during phone teleoperation](paired.jpg)](../demos/Demo_V3.mp4)

Demo V3 at 17 s shows EP-000011. The fixed view gives the arm's position relative to the basket. The red ball occupies much of the wrist view, where a finger also obscures its edge. This motivates a controlled comparison of camera inputs. A single image pair cannot establish a performance benefit.

## Dataset construction

[![Earlier recording interface with joint feedback](teaching.jpg)](../demos/Demo_V2.mp4)

Demo V2 at 32 s shows the earlier hand-guided setup. Its adjacent panels do not establish two independent camera streams. In the later phone study the pipeline pairs two images with joint feedback and labels each valid transition with the next observed joint vector. A gap breaks the sequence. The [12-episode audit](../../experiments/M2-030/episodes.csv) records the resulting counts by split.

## SmolVLA fine-tuning

![Training histories in three rounds](loss.svg)

Each panel shows a trailing mean within a run. Sampling, weighting and stopping rules changed between rounds, so loss values and vertical scales should be read within each panel. The [common evaluation](../../experiments/M2-031/figures/02_offline.svg) compares checkpoints on the same 352 five-step windows.

![Observed and predicted joint angles for one moving window](window.svg)

The first point is the observed state. The following five points compare recorded next states with predictions from the same starting observation. Window 245 is the median by peak joint displacement among 175 windows exceeding 5° in at least one joint. Selection used recorded motion alone. The trace illustrates one second of prediction, without feedback.

## Closed-loop evaluation and failure analysis

| Loss of contact | Geometric transfer | Standalone policy |
|---|---|---|
| [![Ball on the table](drop.jpg)](drop.jpg) | [![Ball between the fingers above the table](lift.jpg)](lift.jpg) | [![Arm above the ball](policy.jpg)](policy.jpg) |
| transfer0 · 6.6 s | motor0 · 9.0 s | V16pure · 10.0 s |

These M2-030 stills use video time. In transfer0 bilateral contact lasted 0.40 s without a qualifying lift. In motor0 the geometric controller lifted the ball by 73.33 mm. In V16pure the closest TCP distance was 108.38 mm. Drive and contact conditions differ across these examples. For a controlled comparison see the [paired study](../../experiments/M2-031/README.md) and the [friction experiment](../../experiments/M2-031/figures/05_friction.svg).

## Physics-based simulation and the hardware gap

| External photograph | Bullet simulation |
|---|---|
| [![Physical gripper at tabletop height](../hardware/images/08-side.jpg)](../hardware/README.md) | [![Simulated transfer](transfer.jpg)](../demos/Demo_V3.mp4) |

The photograph and Demo V3 at 56 s show different moments in different scenes. Compare the mount and approach angle, not pixel positions. The [episode-level geometry comparison](../../experiments/M2-031/figures/04_episodes.svg) quantifies how changing the shoulder reference affects replay. A lower median penetration still leaves substantial outliers.

## Sources and scope

The images above are stills from the three archived demos and M2-030 videos 01, 03 and 05, plus the hardware photograph. The [historical trial table](../../experiments/M2-030/trials.csv) and [evaluation audit](../../experiments/M2-031/audit.md) distinguish measured events from acceptance decisions. To regenerate the two charts, run `python plot.py PATH_TO_RUNS` in this directory with NumPy and Matplotlib. This requires the local M2-013, M2-016 and M2-018 metric logs and M2-019 common.npz. The public repository includes derived figures and summary tables. Private recordings and full prediction arrays remain outside it.

## Research questions

1. How well do short-horizon joint errors predict physical success?
2. How much of a failed replay can be explained by the mounting reference, finger geometry and contact assumptions?
3. Does a learned approach help when handover is available? Can a dual-view policy close the loop independently?

## Contributions

| Responsibility | Scope |
|---|---|
| Personal work | I assembled and positioned the hardware, collected and reviewed demonstrations, measured physical dimensions, identified the tissue contact layer and set the research questions and acceptance criteria. |
| AI-assisted development | I used ChatGPT and Codex for software implementation, diagnostic design, execution of offline comparisons, regression tests, plots and documentation. The accompanying scripts and failure records make these results inspectable. |
| Upstream work | Waveshare supplies the arm description and meshes. ROS 2 and MoveIt 2 provide the robotics stack. LeRobot and SmolVLA supply the data and policy framework. Bullet computes contacts. Hugging Face [LeLab](https://github.com/huggingface/leLab) provides the interface on which I based the local RoArm Lab extension. |

## Controller inputs and evaluation paths

[Earlier single-view evaluation diagram](../../experiments/M2-031/figures/01_pipeline.svg)

<details>
<summary>System graph and information available to each controller</summary>

```mermaid
flowchart TD
    A[Fixed and wrist cameras] --> C[Host clock pairing at 5 Hz]
    B[Six joint feedback channels] --> C
    C --> D[Episode splits and derived actions]
    D --> E[Dual-view LeRobot v3 candidates]
    D --> O[Time cutoff and transition checks]
    O --> G[SmolVLA checkpoints]
    F[Earlier single-view demonstrations] --> G
    G --> H[Policy-only control]
    N --> P[Trajectory and failure analysis]
    G --> I[Hybrid approach and handoff]
    J[Simulated ball position] --> K[Geometric controller]
    K --> I
    H --> L[Bullet contact simulation]
    I --> L
    K --> L
    B --> M[Recorded trajectory replay]
    M --> L
    L --> N[Contact, lift, hold and placement checks]
    L --> Q[Current rendered views and joint state]
    Q --> H
```

</details>

## Demonstration cohorts and timing

The first dataset comprised **36 hand-assisted demonstrations**. A separate collection used phone teleoperation at 5 Hz. The initial 12 phone episodes paired 6,826 of 6,928 scheduled samples on a common host clock (98.53%). An offline gripper-range audit recovered 214 transitions, yielding [5,706 derived actions](../../experiments/M2-030/episodes.csv). The front, wrist and dual-view LeRobot v3 candidates share the original 6/3/3 split.

The next collection added 24 successes at six approximate grid positions, 21 operator failures and three camera timeouts. In nine failures the ball moved outside the fingers during closure. Of the **36 phone successes**, 35 retained eligible windows after screening. One lacked clear evidence of active opening. No failure or timeout entered behavior cloning.

**Why pairing rate can mislead.** Reassigning frames across the grid recordings increased pairing from 99.14% to 99.48% and recovered 694 transitions. This choice can depend on future information. Round five instead used a feedback-time cutoff for both images. The application did not log buffer arrival, so online availability still needs verification. [Timing, failure and state-coverage audit](../../experiments/M2-035/README.md)

![Support for historical queries in the original, pooled and screened data](../../experiments/M2-035/figures/support.svg)

Under the original pairing rule, pooling the training candidates reduced historical states outside the J4 range from **806 to 5 of 1,341**. The final cutoff-based training set covers the entire J4 interval, yet only **163** queries have a six-angle neighbor within 5° in at least two training episodes.

## Fine-tuning and prediction error

**Does a smaller joint prediction error lead to a successful grasp?** On 352 historical five-step windows, fine-tuning reduced SmolVLA's mean absolute joint error from 9.972° to 2.224°. Simply holding the current pose scored 0.932°. Neither metric tells us whether two fingers can lift a ball.

I compared action-expert checkpoints on the same six-task evaluation windows. Validation layout D selected step 800 in round 2 and step 600 in round 3. Layout E had already been inspected during earlier work. The corresponding historical dynamics tests recorded **0/21** and **0/120** placements under different test protocols. Short windows reward a prediction close to the starting pose, especially during pauses.

![Five-step mean absolute joint errors](../../experiments/M2-031/figures/02_offline.svg)

Round four trained each unweighted policy for 300 updates on 300 of 2,092 eligible five-step windows. The front, wrist and dual-view models touched the ball in 2, 4 and 0 of six simulated trials, respectively. None secured a grasp. The dual-view model predicted a mean **22.01° closing motion** on 18 stationary windows. [Round-four counts](../../experiments/M2-035/round4.csv) · [Gripper drift](../../experiments/M2-035/drift.csv)

### Round five · Can the policy initiate motion?

I trained the action expert on **1,515 windows from 23 episodes**, with separate validation and historical diagnostic episodes. Each run reached 100% window coverage over 4,545 draws. A predicts absolute angles. B predicts changes relative to the current pose. C branches from B after one pass and resamples key phases. I selected C at update 1,137 using a fixed validation subset before running the closed-loop trials.

| Method | Joint MAE (°) | Within 50 mm | Touched | Grasped |
|---|---:|---:|---:|---:|
| Hold current pose | 0.624 | — | — | — |
| A · Absolute | 1.653 | 7/18 | 1/18 | 0/18 |
| B · Displacement | 0.890 | 6/18 | 3/18 | 0/18 |
| C · Resampled displacement | 0.900 | 6/18 | 4/18 | 0/18 |

MAE averages five future steps and six joints across 604 windows from nine validation episodes, including the selection subset. The three physical columns use the same 18 simulated scenes and a 24 s horizon. Holding the current pose is an offline comparison only. B had lower aggregate error than A but reached the target less often in this small sample.

[![Approach, contact and grasp in matched simulations](../../experiments/M2-037/figures/paired.png)](../../experiments/M2-037/README.md)

C predicted the opening direction in all 22 release windows. During the 16 closure windows its average final change was only −0.47°, compared with −10.07° in the demonstrations.

**Where did the grasp fail?** In 51 of 54 round-five trials, the policy had yet to request the 47° opening by the closest approach of the gripper reference point. That angle provides clearance for one specific simulated ball pose. No table guard had intervened at that stage.

The fixed finger also missed the target. Of the 19 approaches that came within 50 mm, only one passed even the fixed side of the [two-pad alignment test](../../experiments/M2-037/projection.csv) before contact or the end of the trial. Both views showed the ball at the decision preceding each of the eight first contacts. Only the moving finger touched it. No load reached the inner paper patches in those trials. [Opening and timing](../../experiments/M2-038/) · [Which camera showed the ball?](../../experiments/M2-037/figures/visibility.svg)

[Training, normalization and errors](../../experiments/M2-036/) · [Fourth vs. fifth round](../../experiments/M2-037/videos/rounds.mp4) · [Absolute vs. displacement](../../experiments/M2-037/videos/absolute-delta.mp4) · [Contact analysis](../../experiments/M2-037/)

## Physics-based simulation and failure analysis

The original 12 successful phone demonstrations yielded **0/12** accepted grasps in direct simulation replay. Changing the shoulder reference from 123.059 mm to the 136 mm candidate reduced the median peak fixed-finger penetration from 15.67 to 2.73 mm. The installation reference of 126.059 mm gave 12.67 mm. Episode 014 still penetrated by 29.76 mm. The 136 mm setting is a simulation hypothesis pending independent calibration.

| Mounting reference | Episode variation |
|---|---|
| ![Paired heights](../../experiments/M2-031/figures/03_geometry.svg) | ![Per-episode penetration](../../experiments/M2-031/figures/04_episodes.svg) |

For the 45 mm ball, the reference geometric controller lifted the center by **74.51 mm**. Simultaneous unsupported contact above the lift threshold lasted **6.85 s**, including **2.40 s** of commanded stationary holding. Three fresh-scene repeats and one finer-step check passed. The assumed 25 g mass, 0.3 mm patches and effective friction of 1.0 remain uncalibrated. Results depend on both alignment and contact dynamics.

[Contact friction experiment](../../experiments/M2-031/figures/05_friction.svg) · [Force, height and slip trace](../../experiments/M2-031/figures/08_trajectory.svg) · [Historical evidence](../../experiments/M2-030/)

### Robustness under matched perturbations

[![Geometric controller placement sensitivity across 18 matched scenes](../../experiments/M2-038/figures/release.svg)](../../experiments/M2-038/README.md)

Eight nominal trials ended with a settled ball but failed the strict release test. In each case one 4.17 ms sample failed the bilateral contact check during transfer. A momentum audit found positive-separation impulses that the original force log omitted. The published scores retain these failures. [Inspect the simulated force trace](../../experiments/M2-038/videos/gap.mp4)

All 36 recorded-feedback replays failed the strict grasp or safety checks. Changing a fingertip-only diagnostic threshold from 0 to 3 mm reduced flagged geometric samples from 487 to 426. The controller rejected unsafe proposals throughout, so execution and acceptance stayed unchanged. [Replay and scoring details](../../experiments/M2-038/README.md)

## Can an earlier policy improve the approach?

In 30 paired M2-031 scenes, the policy alone placed the ball in **0/30** trials. A 165 mm handover achieved **21/30**, versus **28/30** for a fixed waypoint with the same geometric controller. These data provide no evidence of a placement advantage from the learned approach. The comparisons use matched starting poses, object locations, seeds and a 24 s ceiling. Round 2 step 800 receives a rendered front image, language and joint feedback. The handover test sees the simulated ball center, and the geometric controller also knows the basket pose. This information advantage limits causal claims about the learned policy.

![Paired geometric, policy, hybrid and waypoint results](../../experiments/M2-031/figures/06_controllers.svg)

- **Approach.** At 2 s, mean TCP-to-ball distance had decreased by 37.1 mm for the policy and 46.2 mm for the fixed waypoint.
- **Handover.** At 165, 100, 50 and 25 mm, the policy reached the handover condition in 30, 5, 1 and 0 of 30 scenes. Later switches leave less time for the geometric sequence.
- **Safety.** With a 165 mm handover threshold, the ball settled in the basket after a qualifying grasp in 27 trials. Six of those trials also had an out-of-range command before clipping, leaving 21 accepted placements. No measured joint crossed its limit in this group.
- **Failure.** Standalone control produced bilateral contact in 0/30 scenes. 17/30 trials triggered a joint-limit veto. A rejected command need not mean a physical limit was crossed. [Failure counts](../../experiments/M2-031/figures/07_outcomes.svg)
- **Evaluation.** The previous placement test required a named release phase. Relabeling successful traces reproduced the false negative. Physical rescoring preserved all original acceptance decisions on the unmodified archive. The new integrator also removes dependence on phase names during free fall.

## Reproducibility

| Question | Entry point |
|---|---|
| Which records entered training? | [Check the aggregate tables and timestamp rule](../../experiments/M2-035/) |
| How did the action targets differ? | [Compare the training protocols](../../experiments/M2-036/) |
| How reliable are the physical outcomes? | [Reintegrate simulated trials](../../experiments/M2-037/) and [audit contact sensitivity](../../experiments/M2-038/) |
| Can the arm grasp without a learned policy? | [Build and run the minimal Bullet experiment](../../examples/minimal_physics_grasp/) |
| What changes when control switches later? | [Replay simulated commands and recompute paired statistics](../../experiments/M2-031/README.md) |
| Which evidence survives a changed label? | [Audit, safety vetoes and tests](../../experiments/M2-031/audit.md) |
| How were earlier trials scored? | [M2-030 historical tables](../../experiments/M2-030/) and [M2-016 interactive replay](../../experiments/M2-016/index.html) |

A local replay integrates dynamics from commands. Generating new model predictions requires the original checkpoint and preprocessing resources. Raw robot recordings, model weights and private machine configuration are excluded.

## Limitations and future research

The handover study tested one prompt and a small region around a known waypoint. The newer grid study uses approximate object positions and uncalibrated camera and contact models. The simplified servo omits full coupling, backlash and structural flex. Human teleoperation documents the physical task. All policy acceptance rates come from simulation.

The historical test episodes have been inspected repeatedly. The next collection reserves a new group for independent evaluation. Round six used current-frame supervision with continuous joint targets. The additional windows did not yield an independent grasp. The next planned tests isolate closure and alignment at one position.

## References and acknowledgements

- [Waveshare RoArm workspace](https://github.com/waveshareteam/roarm_ws) · [Robot description and packages](../../src/) · [Original ROS 2 installation guide](../ros2/)
- [ROS 2](https://docs.ros.org/en/humble/) · [MoveIt 2](https://moveit.picknik.ai/) · [LeRobot and SmolVLA](https://github.com/huggingface/lerobot) · [Bullet](https://github.com/bulletphysics/bullet3)
- [Experiment archive](../../experiments/) · [Data diagnostics](../../experiments/M2-015/README.md) · [Round 2 report](../../experiments/M2-016/reports/report.md) · [All attempts](../../experiments/M2-016/simulation/challenge/progress.json) · [Evaluation](../../experiments/M2-016/reports/evaluation.json) · [Phase statistics](../../experiments/M2-016/reports/phases.csv) · [Loss curves](../../experiments/M2-016/loss.html)
- [Training and source map](../../vla_project/) · [Hardware](../../vla_project/m3s/) · [Demonstration and policy scripts](../../vla_project/smolvla/) · [Round 1](../../vla_project/smolvla/m2_012_014/) · [Round 2](../../vla_project/smolvla/m2_016/) · [Demo V1 source](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/)

Download the repository to view historical interactive HTML locally. Preserve its folder structure. Older scripts can reference unavailable local resources and hardware entry points. Read the [safety notes](../../vla_project/SAFETY.md) first. Demo V1 remains frozen. The Action Adapter remains locked. Upstream components retain their original notices.

[Project documentation](../) · [Project home](../../README.md)
