# Robot manipulation with RoArm-M3-S and SmolVLA

**ZHANG RUINAN** · Robotics, mechanical engineering and embodied AI

## Project Overview

Can a policy that predicts joint motion accurately also pick up an object? This project studies where manipulation fails between a human demonstration, a learned action sequence and physical contact. I use a six-axis RoArm-M3-S to collect demonstrations and a Bullet simulation to isolate errors in geometry, control and friction.

## Video Demonstrations

| [![Wrist and overhead views of a red ball](docs/demos/thumbnails/Demo_V3.png)](https://youtu.be/Vr7XlM8OX38) | [![Hand-guided demonstration recording interface](docs/demos/thumbnails/Demo_V2.png)](https://youtu.be/gp4uGn0Yrf4) | [![ROS 2 planning scene with colored objects](docs/demos/thumbnails/Demo_V1.png)](https://youtu.be/B2ZB2kDi4x4) |
|---|---|---|
| **V3 · Dual-Camera Teleoperation and Physics-Based Grasping** | **V2 · SmolVLA &#124; Real-World Robotic Manipulation Data Collection** | **V1 · Robotic Manipulation** |
| Phone teleoperation on hardware, followed by simulated grasp, lift, transfer and release using geometry feedback. | Hand-guided teaching, visual capture, synchronized six-axis feedback and dataset preparation. | Vision-guided pick-and-place, sorting and obstacle avoidance in ROS 2 and MoveIt 2 simulation. |
| [YouTube](https://youtu.be/Vr7XlM8OX38) · [Original MP4](docs/demos/Demo_V3.mp4) | [YouTube](https://youtu.be/gp4uGn0Yrf4) · [Original MP4](docs/demos/Demo_V2.mp4) | [YouTube](https://youtu.be/B2ZB2kDi4x4) · [Original MP4](docs/demos/Demo_V1.mp4) |

[Video metadata and checksums](docs/demos/) · [Experiment tables and verification script](experiments/M2-030/)

## Research Objectives

- Separate prediction error from errors introduced by the robot geometry, servo response and contact solver.
- Quantify how camera placement, timing gaps and operator assistance affect action supervision.
- Compare geometric, hybrid and learned controllers under the same physical success criteria.

## Hardware and Software

| Component | Role |
|---|---|
| Waveshare RoArm-M3-S | Six joint channels including gripper opening, with manual guidance or phone teleoperation |
| Fixed and wrist cameras | Workspace context and close-range contact observations |
| Ubuntu 22.04, ROS 2 Humble, MoveIt 2 | Robot description, planning and visualization |
| LeRobot v3, SmolVLA | Episode-based datasets, action-expert fine-tuning and offline evaluation |
| Bullet | Rigid-body contact, collision checks and replay with a simplified servo model |

## System Architecture

```mermaid
flowchart TD
    A[Fixed and wrist cameras] --> C[Host clock pairing at 5 Hz]
    B[Six joint feedback channels] --> C
    C --> D[Episode splits and derived actions]
    D --> E[Dual-view LeRobot v3 candidates]
    F[Earlier single-view demonstrations] --> G[SmolVLA checkpoints]
    G --> H[Policy-only control]
    G --> I[Hybrid approach and handoff]
    J[Simulated ball position] --> K[Geometric controller]
    K --> I
    H --> L[Bullet contact simulation]
    I --> L
    K --> L
    B --> M[Recorded trajectory replay]
    M --> L
    L --> N[Contact, lift, hold and placement checks]
```

## Demonstration and Data Collection

M2-023–028 developed and tested a dual-camera teaching interface. Twelve successful human-operated episodes cover four trials each at left, center and right. **6,826 of 6,928** scheduled samples paired both views with joint feedback within the host-clock window (**98.53%**). Camera exposures were not hardware synchronized.

The M2-028 offline gripper-range audit increased the number of valid next-state labels from 5,492 to **5,706**. The label at time *t* is the next valid absolute joint vector *q(t+1)*. It is derived from feedback and does not recover the original command or contact force. Gaps break action windows. Front, wrist and paired-view LeRobot v3 candidates share the same 6/3/3 train, validation and test episode split. Dataset readback was checked for all three views.

## SmolVLA Fine-tuning

The earlier action-expert experiments used 36 hand-assisted demonstrations at 5 Hz. The later dual-camera set has not been used to train these checkpoints. Round 2 added 1,200 CPU training steps. Validation layout D selected step 800. Round 3 selected step 600.

| Predictor | Five-step joint MAE on 352 shared layout E windows |
|---|---:|
| Hold current pose | 0.932° |
| Original SmolVLA | 9.972° |
| Round 1, step 1000 | 2.726° |
| Round 2, step 800 | 2.224° |
| Round 3, step 600 | 2.562° |

The hold baseline had the lowest error. Short windows can reward small motions even when the task requires a decisive grasp. Layout E had already informed historical analyses. The six-task dynamics trials produced 0/21 successful placements in round 2 and 0/120 in round 3.

## Physics-Based Simulation

M2-029 replayed measured joint states through forward kinematics. Median peak fixed-finger penetration below the table across 12 episodes was 15.67 mm at the original 123.059 mm shoulder height, 12.67 mm at the 126.059 mm factory installation reference, and 2.73 mm at **136 mm**. This preferred simulation setting includes the mounting offset and still needs precise physical calibration. The table remained at zero.

M2-030 modeled the thin tissue on the inner finger surfaces with local contact patches. In a representative run the 45 mm ball had an assumed mass of 25 g, pad thickness was 0.3 mm and effective friction was 1.0. Bullet integrated the free ball under gravity. The arm used finite torque limits with simplified joint dynamics. The simulator checked table clearance throughout.

## Experimental Results

A grasp required bilateral contact, at least 20 mm of unsupported lift and a stable hold of at least two seconds, subject to collision, motion and numerical checks. Placement additionally required release into the basket.

| M2-030 control source | Simulated outcome | Interpretation |
|---|---|---|
| A · Geometric feedback | 3/3 repeat placements, plus a successful 480 Hz check | The controller used the simulated ball position. The reference run lifted 74.51 mm and maintained bilateral contact above the lift threshold for 6.85 s, including 2.40 s stationary. |
| B · SmolVLA with geometric handoff | 2/2 placements | SmolVLA initiated the approach. Geometry controlled final alignment, grasp and transfer. The matched geometric baseline also succeeded. |
| C · SmolVLA alone | 0/2 grasps with the original task prompt | Neither checkpoint achieved independent grasping. Smoothing and a shorter prompt also failed in separate trials. |

Direct replay of phone demonstrations achieved 0/12 grasps. A frozen local correction using simulated geometry achieved 3/12 grasps followed by return to the pickup site. Basket placement was outside that protocol. [Inspect episode and trial results](experiments/M2-030/README.md).

## Current Limitations

Small, deliberately selected simulation contrasts establish feasibility under specific assumptions. Real paper friction, servo compliance, shoulder geometry and payload remain uncertain. One episode still reaches 29.76 mm of geometric penetration. Full coupled arm dynamics and autonomous hardware grasping remain unverified.

## Future Research

Measure gripper geometry and friction independently, assess robustness to pose and timing shifts, and compare camera ablations on held-out layouts. Evaluate key contact transitions alongside joint error to distinguish a useful policy from one that simply stays near the current state.

## Research archive

Download the repository and open [the M2-016 interactive replay](experiments/M2-016/index.html) locally with its directory structure intact. It compares six instructions and predicted joint trajectories using simulated visuals. No robot is needed.

- [Data diagnostics](experiments/M2-015/README.md) · [Round 2 report](experiments/M2-016/reports/report.md) · [Dynamics attempts](experiments/M2-016/simulation/challenge/progress.json) · [Evaluation](experiments/M2-016/reports/evaluation.json) · [Phase statistics](experiments/M2-016/reports/phases.csv) · [Loss curves](experiments/M2-016/loss.html)
- [ROS workspace](src/) · [ROS 2 setup](ROS2_ROARM.md) · [Waveshare upstream](https://github.com/waveshareteam/roarm_ws) · [Demo V1 frozen source](vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/)
- [Project documentation](vla_project/) · [Hardware and cameras](vla_project/m3s/) · [Learning and replay code](vla_project/smolvla/) · [Round 1](vla_project/smolvla/m2_012_014/) · [Round 2](vla_project/smolvla/m2_016/) · [Experiments](experiments/)

This public snapshot excludes raw demonstration datasets, weights, credentials and private machine configuration. Selected scripts depend on unpublished resources and local paths. Read the [safety notes](vla_project/SAFETY.md) before reviewing hardware entry points. Demo V1 remains frozen and the Action Adapter remains locked. Upstream components retain their original copyright and license terms.

## Author

**ZHANG RUINAN**
Research interests include robot manipulation, mechanical design, imitation learning and vision-language-action policy robustness.
