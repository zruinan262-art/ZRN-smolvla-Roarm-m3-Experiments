# Investigating the Robustness of Vision-Language-Action Policies on a Low-Cost Robotic Arm

**ZHANG RUINAN** · RoArm-M3-S · SmolVLA · ROS 2 and MoveIt 2

**Does a smaller joint prediction error lead to a successful grasp?** On 352 historical five-step windows, fine-tuning reduced SmolVLA's mean absolute joint error from 9.972° to 2.224°. Simply holding the current pose scored 0.932°. Neither metric tells us whether two fingers can lift a ball.

The study covers **36 successful dual-camera teleoperation episodes** and **21 human failures**. In 18 matched Bullet scenes, the round-five absolute-target policy reached within 50 mm of the ball seven times. The policy chosen by the validation score touched it four times. **No policy achieved two-finger contact in the 24 s trials.** A geometric controller given the object positions grasped the ball in all 18 scenes and completed nine accepted placements.


[Demonstrations and failures](experiments/M2-035/) · [Training protocol](experiments/M2-036/) · [Closed-loop evaluation](experiments/M2-037/) · [Release and clearance](experiments/M2-038/) · [Run a CPU grasp](examples/minimal_physics_grasp/)

[![Side view of the RoArm-M3-S gripper at the red ball, with the white basket on the left](docs/hardware/images/08-side.jpg)](docs/hardware/README.md)

*Physical setup.* The wrist camera sits above the fingers. This external view documents the contact pose. All autonomous trials below took place in simulation. [Hardware gallery and two short clips](docs/hardware/README.md)

## Video demonstrations

| Preview | Experimental setting |
|---|---|
| [![V3 dual camera demonstration](docs/demos/thumbnails/Demo_V3.png)](https://youtu.be/Vr7XlM8OX38) | **V3 · Dual-camera teleoperation and physics-based grasping**<br>Phone teleoperation on the real arm, followed by a separate Bullet simulation. A geometric controller uses the simulated ball and basket positions to grasp, carry and release the ball.<br>[YouTube](https://youtu.be/Vr7XlM8OX38) · [Original MP4](docs/demos/Demo_V3.mp4) |
| [![V2 recording interface](docs/demos/thumbnails/Demo_V2.png)](https://youtu.be/gp4uGn0Yrf4) | **V2 · Real-world data collection for SmolVLA**<br>Hand-guided demonstrations, image capture, time-aligned joint feedback and dataset construction.<br>[YouTube](https://youtu.be/gp4uGn0Yrf4) · [Original MP4](docs/demos/Demo_V2.mp4) |
| [![V1 planning scene](docs/demos/thumbnails/Demo_V1.png)](https://youtu.be/B2ZB2kDi4x4) | **V1 · Robotic manipulation**<br>Vision-guided pick-and-place, sorting and obstacle avoidance in ROS 2 and MoveIt 2 simulation.<br>[YouTube](https://youtu.be/B2ZB2kDi4x4) · [Original MP4](docs/demos/Demo_V1.mp4) |

## Research questions

1. How well do short-horizon joint errors predict physical success?
2. How much of a failed replay can be explained by the mounting reference, finger geometry and contact assumptions?
3. Does a learned approach help when handover is available? Can a dual-view policy close the loop independently?

## Experimental platform

<p align="center">
  <a href="docs/hardware/images/02-workspace.jpg"><img src="docs/hardware/images/02-workspace.jpg" width="30%" alt="Bench-mounted arm, three colored balls and a white basket"></a>
  <a href="docs/hardware/images/10-wrist.jpg"><img src="docs/hardware/images/10-wrist.jpg" width="39.7%" alt="Wrist camera board above the gripper"></a>
  <a href="docs/hardware/images/06-paper-contact.webp"><img src="docs/hardware/images/06-paper-contact.webp" width="25.3%" alt="Tissue lining on the inner finger surfaces near the red ball"></a>
</p>

*From left to right — workspace, wrist camera and finger contact surfaces.* Select any image for the full view.

**Hardware configuration.** The bench-mounted Waveshare RoArm-M3-S reports five arm angles and a gripper angle (J6). The photographs show red, green and blue balls with a white basket. The paired controller study uses a single red ball. ROS 2 Humble and MoveIt 2 support the planning demonstrations. Bullet simulates contact.

**Dual-view observation.** A fixed camera covers the workspace. A second camera moves with the wrist and can observe the fingers at close range. The [camera mounts](docs/hardware/README.md) explain the two viewpoints. The original handover study used a rendered front view. The newer experiments compare dual-view policies with the same front and wrist ordering used in training.

**End-effector contact.** I lined the inner fingers with thin tissue to improve friction. The simulator represents this interface with local contact patches. The [friction sweep](experiments/M2-031/figures/05_friction.svg) tests assumptions about the interface. The photos cannot establish friction, contact force or lift duration.

## Contributions

| Responsibility | Scope |
|---|---|
| Personal work | I assembled and positioned the hardware, collected and reviewed demonstrations, measured physical dimensions, identified the tissue contact layer and set the research questions and acceptance criteria. |
| AI-assisted development | I used ChatGPT and Codex for software implementation, diagnostic design, execution of offline comparisons, regression tests, plots and documentation. The accompanying scripts and failure records make these results inspectable. |
| Upstream work | Waveshare supplies the arm description and meshes. ROS 2 and MoveIt 2 provide the robotics stack. LeRobot and SmolVLA supply the data and policy framework. Bullet computes contacts. |

## System architecture

![Three paths from physical data and simulated geometry to evaluation](experiments/M2-031/figures/01_pipeline.svg)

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

## Dataset and demonstration collection

[![Global and wrist views during human teleoperation](docs/evidence/paired.jpg)](docs/evidence/README.md)

*Demo V3, EP-000011.* The global view shows the workspace while the wrist view shows the red ball at the fingers. [Compare the recording interfaces, predicted trajectories and physical outcomes](docs/evidence/README.md).

The first dataset comprised **36 hand-assisted demonstrations**. A separate collection used phone teleoperation at 5 Hz. The initial 12 phone episodes paired 6,826 of 6,928 scheduled samples on a common host clock (98.53%). An offline gripper-range audit recovered 214 transitions, yielding [5,706 derived actions](experiments/M2-030/episodes.csv). The front, wrist and dual-view LeRobot v3 candidates share the original 6/3/3 split.

The next collection added 24 successes at six approximate grid positions, 21 operator failures and three camera timeouts. In nine failures the ball moved outside the fingers during closure. Of the **36 phone successes**, 35 retained eligible windows after screening. One lacked clear evidence of active opening. No failure or timeout entered behavior cloning.

**Why pairing rate can mislead.** Reassigning frames across the grid recordings increased pairing from 99.14% to 99.48% and recovered 694 transitions. This choice can depend on future information. Round five instead used a feedback-time cutoff for both images. The application did not log buffer arrival, so online availability still needs verification. [Timing, failure and state-coverage audit](experiments/M2-035/README.md)

![Support for historical queries in the original, pooled and screened data](experiments/M2-035/figures/support.svg)

Under the original pairing rule, pooling the training candidates reduced historical states outside the J4 range from **806 to 5 of 1,341**. The final cutoff-based training set covers the entire J4 interval, yet only **163** queries have a six-angle neighbor within 5° in at least two training episodes.

## Fine-tuning and prediction error

I compared action-expert checkpoints on the same six-task evaluation windows. Validation layout D selected step 800 in round 2 and step 600 in round 3. Layout E had already been inspected during earlier work. The corresponding historical dynamics tests recorded **0/21** and **0/120** placements under different test protocols. Short windows reward a prediction close to the starting pose, especially during pauses.

![Five-step mean absolute joint errors](experiments/M2-031/figures/02_offline.svg)

Round four trained each unweighted policy for 300 updates on 300 of 2,092 eligible five-step windows. The front, wrist and dual-view models touched the ball in 2, 4 and 0 of six simulated trials, respectively. None secured a grasp. The dual-view model predicted a mean **22.01° closing motion** on 18 stationary windows. [Round-four counts](experiments/M2-035/round4.csv) · [Gripper drift](experiments/M2-035/drift.csv)

### Round five · Can the policy initiate motion?

I trained the action expert on **1,515 windows from 23 episodes**, with separate validation and historical diagnostic episodes. Each run reached 100% window coverage over 4,545 draws. A predicts absolute angles. B predicts changes relative to the current pose. C branches from B after one pass and resamples key phases. I selected C at update 1,137 using a fixed validation subset before running the closed-loop trials.

| Method | Joint MAE (°) | Within 50 mm | Touched | Grasped |
|---|---:|---:|---:|---:|
| Hold current pose | 0.624 | — | — | — |
| A · Absolute | 1.653 | 7/18 | 1/18 | 0/18 |
| B · Displacement | 0.890 | 6/18 | 3/18 | 0/18 |
| C · Resampled displacement | 0.900 | 6/18 | 4/18 | 0/18 |

MAE averages five future steps and six joints across 604 windows from nine validation episodes, including the selection subset. The three physical columns use the same 18 simulated scenes and a 24 s horizon. Holding the current pose is an offline comparison only. B had lower aggregate error than A but reached the target less often in this small sample.

[![Approach, contact and grasp in matched simulations](experiments/M2-037/figures/paired.png)](experiments/M2-037/README.md)

C predicted the opening direction in all 22 release windows. During the 16 closure windows its average final change was only −0.47°, compared with −10.07° in the demonstrations.

**Where did the grasp fail?** In 51 of 54 round-five trials, the policy had yet to request the 47° opening by the closest approach of the gripper reference point. That angle provides clearance for one specific simulated ball pose. No table guard had intervened at that stage.

The fixed finger also missed the target. Of the 19 approaches that came within 50 mm, only one passed even the fixed side of the [two-pad alignment test](experiments/M2-037/projection.csv) before contact or the end of the trial. Both views showed the ball at the decision preceding each of the eight first contacts. Only the moving finger touched it. No load reached the inner paper patches in those trials. [Opening and timing](experiments/M2-038/) · [Which camera showed the ball?](experiments/M2-037/figures/visibility.svg)

[Training, normalization and errors](experiments/M2-036/) · [Fourth vs. fifth round](experiments/M2-037/videos/rounds.mp4) · [Absolute vs. displacement](experiments/M2-037/videos/absolute-delta.mp4) · [Contact analysis](experiments/M2-037/)

## Physics-based simulation and failure analysis

The original 12 successful phone demonstrations yielded **0/12** accepted grasps in direct simulation replay. Changing the shoulder reference from 123.059 mm to the 136 mm candidate reduced the median peak fixed-finger penetration from 15.67 to 2.73 mm. The installation reference of 126.059 mm gave 12.67 mm. Episode 014 still penetrated by 29.76 mm. The 136 mm setting is a simulation hypothesis pending independent calibration.

| Mounting reference | Episode variation |
|---|---|
| ![Paired heights](experiments/M2-031/figures/03_geometry.svg) | ![Per-episode penetration](experiments/M2-031/figures/04_episodes.svg) |

For the 45 mm ball, the reference geometric controller lifted the center by **74.51 mm**. Simultaneous unsupported contact above the lift threshold lasted **6.85 s**, including **2.40 s** of commanded stationary holding. Three fresh-scene repeats and one finer-step check passed. The assumed 25 g mass, 0.3 mm patches and effective friction of 1.0 remain uncalibrated. Results depend on both alignment and contact dynamics.

[Contact friction experiment](experiments/M2-031/figures/05_friction.svg) · [Force, height and slip trace](experiments/M2-031/figures/08_trajectory.svg) · [Historical evidence](experiments/M2-030/)

### Robustness under matched perturbations

[![Geometric controller placement sensitivity across 18 matched scenes](experiments/M2-038/figures/release.svg)](experiments/M2-038/README.md)

Eight nominal trials ended with a settled ball but failed the strict release test. In each case one 4.17 ms sample failed the bilateral contact check during transfer. A momentum audit found positive-separation impulses that the original force log omitted. The published scores retain these failures. [Inspect the simulated force trace](experiments/M2-038/videos/gap.mp4)

All 36 recorded-feedback replays failed the strict grasp or safety checks. Changing a fingertip-only diagnostic threshold from 0 to 3 mm reduced flagged geometric samples from 487 to 426. The controller rejected unsafe proposals throughout, so execution and acceptance stayed unchanged. [Replay and scoring details](experiments/M2-038/README.md)

## Can an earlier policy improve the approach?

In 30 paired M2-031 scenes, the policy alone placed the ball in **0/30** trials. A 165 mm handover achieved **21/30**, versus **28/30** for a fixed waypoint with the same geometric controller. These data provide no evidence of a placement advantage from the learned approach. The comparisons use matched starting poses, object locations, seeds and a 24 s ceiling. Round 2 step 800 receives a rendered front image, language and joint feedback. The handover test sees the simulated ball center, and the geometric controller also knows the basket pose. This information advantage limits causal claims about the learned policy.

![Paired geometric, policy, hybrid and waypoint results](experiments/M2-031/figures/06_controllers.svg)

- **Approach.** At 2 s, mean TCP-to-ball distance had decreased by 37.1 mm for the policy and 46.2 mm for the fixed waypoint.
- **Handover.** At 165, 100, 50 and 25 mm, the policy reached the handover condition in 30, 5, 1 and 0 of 30 scenes. Later switches leave less time for the geometric sequence.
- **Safety.** With a 165 mm handover threshold, the ball settled in the basket after a qualifying grasp in 27 trials. Six of those trials also had an out-of-range command before clipping, leaving 21 accepted placements. No measured joint crossed its limit in this group.
- **Failure.** Standalone control produced bilateral contact in 0/30 scenes. 17/30 trials triggered a joint-limit veto. A rejected command need not mean a physical limit was crossed. [Failure counts](experiments/M2-031/figures/07_outcomes.svg)
- **Evaluation.** The previous placement test required a named release phase. Relabeling successful traces reproduced the false negative. Physical rescoring preserved all original acceptance decisions on the unmodified archive. The new integrator also removes dependence on phase names during free fall.

## Reproducibility

| Question | Entry point |
|---|---|
| Which records entered training? | [Check the aggregate tables and timestamp rule](experiments/M2-035/) |
| How did the action targets differ? | [Compare the training protocols](experiments/M2-036/) |
| How reliable are the physical outcomes? | [Reintegrate simulated trials](experiments/M2-037/) and [audit contact sensitivity](experiments/M2-038/) |
| Can the arm grasp without a learned policy? | [Build and run the minimal Bullet experiment](examples/minimal_physics_grasp/) |
| What changes when control switches later? | [Replay simulated commands and recompute paired statistics](experiments/M2-031/README.md) |
| Which evidence survives a changed label? | [Audit, safety vetoes and tests](experiments/M2-031/audit.md) |
| How were earlier trials scored? | [M2-030 historical tables](experiments/M2-030/) and [M2-016 interactive replay](experiments/M2-016/index.html) |

A local replay integrates dynamics from commands. Generating new model predictions requires the original checkpoint and preprocessing resources. Raw robot recordings, model weights and private machine configuration are excluded.

## Limitations and future research

The handover study tested one prompt and a small region around a known waypoint. The newer grid study uses approximate object positions and uncalibrated camera and contact models. The simplified servo omits full coupling, backlash and structural flex. Human teleoperation documents the physical task. All policy acceptance rates come from simulation.

The historical test episodes have been inspected repeatedly. The next collection reserves a new group for independent evaluation. I would log actual frame arrival times, measure the finger contact surfaces and compare current-frame supervision with six consecutive image pairs. This would test whether broader coverage helps the policy initiate opening, align both fingers and close on time.

## References and acknowledgements

- [Waveshare RoArm workspace](https://github.com/waveshareteam/roarm_ws) · [Robot description and packages](src/) · [Original ROS 2 installation guide](ROS2_ROARM.md)
- [ROS 2](https://docs.ros.org/en/humble/) · [MoveIt 2](https://moveit.picknik.ai/) · [LeRobot and SmolVLA](https://github.com/huggingface/lerobot) · [Bullet](https://github.com/bulletphysics/bullet3)
- [Experiment archive](experiments/) · [Data diagnostics](experiments/M2-015/README.md) · [Round 2 report](experiments/M2-016/reports/report.md) · [All attempts](experiments/M2-016/simulation/challenge/progress.json) · [Evaluation](experiments/M2-016/reports/evaluation.json) · [Phase statistics](experiments/M2-016/reports/phases.csv) · [Loss curves](experiments/M2-016/loss.html)
- [Project documentation](vla_project/) · [Hardware](vla_project/m3s/) · [Demonstration and policy scripts](vla_project/smolvla/) · [Round 1](vla_project/smolvla/m2_012_014/) · [Round 2](vla_project/smolvla/m2_016/) · [Demo V1 source](vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/)

Download the repository to view historical interactive HTML locally. Preserve its folder structure. Older scripts can reference unavailable local resources and hardware entry points. Read the [safety notes](vla_project/SAFETY.md) first. Demo V1 remains frozen. The Action Adapter remains locked. Upstream components retain their original notices.

## Author

ZHANG RUINAN · Robot manipulation, mechanical design and vision-language-action policy evaluation.
