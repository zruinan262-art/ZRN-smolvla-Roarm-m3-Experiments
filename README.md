# Investigating the Robustness of Vision-Language-Action Policies on a Low-Cost Robotic Arm

**ZHANG RUINAN** · RoArm-M3-S · SmolVLA · ROS 2 and MoveIt 2

## Project Overview

Can a robot predict joint motion accurately yet miss the object it needs to grasp? I study the robustness of vision-language-action policies by fine-tuning SmolVLA on demonstrations collected with a low-cost RoArm-M3-S. I compare prediction errors on recorded movements with what happens when the policy controls a simulated arm using fresh camera views. The aim is to identify where reaching, finger alignment and grasp initiation break down.

[Research questions](docs/evidence/README.md#research-questions) · [Contributions and AI assistance](docs/evidence/README.md#contributions)

## Video Demonstrations

| Preview | What the video shows |
|---|---|
| <a href="https://youtu.be/Vr7XlM8OX38"><img width="260" src="docs/demos/thumbnails/Demo_V3.png" alt="V3 dual-camera teleoperation"></a> | **V3 · Dual-camera teleoperation**<br>I operate the real arm by phone, then a geometric controller performs a separate simulated pick and place. [MP4](docs/demos/Demo_V3.mp4) |
| <a href="https://youtu.be/gp4uGn0Yrf4"><img width="260" src="docs/demos/thumbnails/Demo_V2.png" alt="V2 recording interface"></a> | **V2 · Demonstration collection**<br>Hand-guided movements produce synchronized images and six joint readings for imitation learning. [MP4](docs/demos/Demo_V2.mp4) |
| <a href="https://youtu.be/B2ZB2kDi4x4"><img width="260" src="docs/demos/thumbnails/Demo_V1.png" alt="V1 planning in RViz"></a> | **V1 · Motion planning**<br>ROS 2 and MoveIt 2 guide a simulated arm through sorting and obstacle avoidance. [MP4](docs/demos/Demo_V1.mp4) |

[Video archive](docs/demos/) · [ROS 2 installation](ROS2_ROARM.md)

## Experimental Platform

<p align="center">
  <a href="docs/hardware/images/02-workspace.jpg"><img src="docs/hardware/images/02-workspace.jpg" width="19%" alt="Robot arm, bench and targets"></a>
  <a href="docs/hardware/images/04-external-camera.jpg"><img src="docs/hardware/images/04-external-camera.jpg" width="35.6%" alt="Fixed camera board and mount"></a>
  <a href="docs/hardware/images/10-wrist.jpg"><img src="docs/hardware/images/10-wrist.jpg" width="25.1%" alt="Wrist camera above the gripper"></a>
  <a href="docs/hardware/images/06-paper-contact.webp"><img src="docs/hardware/images/06-paper-contact.webp" width="16%" alt="Thin paper on the inner finger surfaces"></a>
</p>

| Component | Configuration |
|---|---|
| RoArm-M3-S | Five arm joints and one actuated gripper |
| Observation | Fixed and wrist RGB cameras paired with joint feedback at 5 Hz |
| Task | Pick up a 45 mm red ball and place it in a white basket |

[Hardware photos and contact surfaces](docs/hardware/) · [Data collection and screening](experiments/M2-035/)

## Methodology

![From real demonstrations to closed-loop evaluation in Bullet](docs/evidence/round-five.svg)

I split demonstrations by episode and trained the action expert on 1,515 five-step windows from 23 episodes. At each decision, SmolVLA receives the current images, joint angles and instruction. Bullet simulates the resulting motion and contact, then supplies new observations for the next prediction.

[Training protocol](experiments/M2-036/) · [Simulation and scoring](experiments/M2-037/) · [Reproduce a geometric grasp](examples/minimal_physics_grasp/)

## Experimental Results

**36 successful phone-operated demonstrations** yielded 35 episodes with usable segments. In round five, predicting changes from the current pose reduced mean absolute joint error (MAE) from 1.653° to 0.890° across 604 validation windows.

Each controller faced the same 18 simulated scenes. Reach means the tool center came within 50 mm of the ball center.

| Controller | MAE | Reach | Touch | Grasp |
|---|---:|---:|---:|---:|
| Round 4 · Dual view | 3.557° | 0 | 0 | 0 |
| Round 5 · Absolute | 1.653° | 7 | 1 | 0 |
| Round 5 · Relative | 0.890° | 6 | 3 | 0 |
| Round 5 · Relative, resampled | 0.900° | 6 | 4 | 0 |
| Geometry with known object positions | — | 18 | 18 | 18 |

[![Prediction error during motion and comparison with holding the current pose](experiments/M2-036/figures/motion.png)](experiments/M2-036/figures/motion.svg)

[![Reaching, contact and grasping across matched Bullet scenes](experiments/M2-037/figures/paired.png)](experiments/M2-037/figures/paired.svg)

**SmolVLA reached the ball more often but never grasped it independently.** Only the moving finger made contact. The geometric controller had access to object positions and completed nine accepted placements. All autonomous trials ran in simulation.

[Failure analysis](experiments/M2-038/) · [Training history](docs/evidence/README.md#fine-tuning-and-prediction-error) · [Earlier handover study](experiments/M2-031/) · [Experiment archive](experiments/)

## Future Work

- **Real-world SmolVLA deployment** — measure inference latency and validate observation timing.
- **Robust grasp initiation and alignment** — test when the fingers should open and close.
- **Multi-view visual robustness** — vary occlusion and wrist camera alignment.

[Limitations](docs/evidence/README.md#limitations-and-future-research) · [References and technical documentation](docs/evidence/README.md#references-and-acknowledgements)
