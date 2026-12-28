# Investigating the Robustness of Vision-Language-Action Policies on a Low-Cost Robotic Arm

**Ruinan Zhang（张瑞楠）** · RoArm-M3-S · SmolVLA · ROS 2 and MoveIt 2

## Project Overview

I study why a low-cost arm can reach a ball yet fail to grasp it. I built a dual-camera recording system, fine-tuned SmolVLA on human demonstrations and tested the policy in closed-loop simulation.

[Research plan](docs/research-plan/) · [Experimental evidence](docs/evidence/) · [Contributions and AI assistance](docs/evidence/README.md#contributions)

**December 28, 2026 · [From SmolVLA to RoArm Lab](experiments/LELAB-005/)**

My local LeLab extension reproduced all 420 reference joint targets. But checking those targets alone can miss a problem. In 19 of 383 EP-067 prediction windows, all five target positions of the tool center were above the nominal table while part of the modeled arm reached or crossed it. The first autonomous hardware grasp is still pending.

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

I use Bullet for closed-loop policy trials and a custom LIBERO task built with robosuite and MuJoCo for controller and reward checks.

[Hardware photos and contact surfaces](docs/hardware/) · [Data collection and screening](experiments/M2-035/)

## Methodology

![Dual-camera demonstrations, five-step action prediction and feedback from Bullet](docs/evidence/round-six.svg)

Of 36 successful phone demonstrations, 35 yielded usable episodes. I reserved nine for validation and three for historical testing. The remaining 23 supplied 6,621 windows. Each window pairs current images, joint angles and an instruction with five future joint displacements.

Round six added wrist-image supervision for ball position and visibility and emphasized gripper movements during sampling. In Bullet, SmolVLA predicts five joint targets every second without receiving the ball coordinates.

[Training and evaluation](experiments/M2-039/) · [Earlier 18-scene study](experiments/M2-037/)

## Experimental Results

I tested two pick-and-place tasks with SmolVLA in closed-loop simulation.

| Task | Goal | Outcome |
|---|---|---|
| [Three colors, two baskets](docs/evidence/README.md#fine-tuning-and-prediction-error) | Pick the ball of the requested color and place it in the left or right basket as instructed. | SmolVLA never completed a correct placement. |
| [Six positions, one basket](experiments/M2-039/) | Pick up a red ball from any of six positions in a 2 × 3 grid and place it in one basket. | The gripper came close to the ball in some trials but never secured a grasp. |

## Preparing for a physical trial

In the [GPU benchmark](experiments/M2-041/), a CUDA Graph cut mean offline latency to 205 ms per five-step prediction, compared with 3,269 ms on CPU. Only 13 of 30 calls finished in under 200 ms. In a separate [stationary camera and feedback check](experiments/M2-040/), 12 of 26 replies had two sufficiently recent images. Both timing measurements matter for a 5 Hz loop.

## Future Work

I will isolate closure and lift before adding approach and opening. Future work includes automated expert demonstrations and multi-objective reinforcement learning for success, precision and speed.

[Curriculum and research roadmap](docs/research-plan/) · [Experiment archive](experiments/)
