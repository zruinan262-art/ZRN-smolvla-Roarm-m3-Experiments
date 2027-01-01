# SmolVLA on a Low-Cost Robotic Arm

**Ruinan Zhang（张瑞楠）** · RoArm-M3-S · Vision-Language-Action Learning

Why does a robot arm reach a ball and still miss the grasp? I recorded 36 successful phone-operated demonstrations on a RoArm-M3-S, fine-tuned SmolVLA and tested how the gripper changes the approach.

[Watch the physical demonstration](https://youtu.be/Vr7XlM8OX38) · [Explore RoArm Lab](#roarm-lab) · [Compare experiments](#experimental-results) · [Reproduce the figures](#reproduce-the-analysis)

## Why opening earlier changed the approach

In Bullet, opening the gripper early shifted the tool **52.95 mm** from its original path at three seconds. Feeding the policy the original gripper angle reduced that median shift to **6.07 mm**. Restoring only the wrist image left **41.28 mm** of drift.

[![Paired shifts in 48 matched comparisons, including one exception](experiments/M2-044/paired.svg)](experiments/M2-044/)

**Grasping remains unsolved.** None of the 336 simulated trials achieved a pick. The physical demonstrations below used human control. Autonomous grasping on the real arm remains untested.

[Read the experiment](experiments/M2-044/) · [Inspect the 336 runs](experiments/M2-044/shifts.csv) · [Regenerate the chart](experiments/M2-044/plot.py)

## Demonstrations

| [V3 · Phone control](https://youtu.be/Vr7XlM8OX38) | [V2 · Teaching](https://youtu.be/gp4uGn0Yrf4) | [V1 · Planning](https://youtu.be/B2ZB2kDi4x4) |
|---|---|---|
| [![Two camera views during phone teleoperation](docs/demos/thumbnails/Demo_V3.png)](https://youtu.be/Vr7XlM8OX38) | [![Recording a demonstration with joint feedback](docs/demos/thumbnails/Demo_V2.png)](https://youtu.be/gp4uGn0Yrf4) | [![Simulated robot arm planning in RViz](docs/demos/thumbnails/Demo_V1.png)](https://youtu.be/B2ZB2kDi4x4) |
| Real arm, then geometric control in simulation. | Hand-guided recording on the real arm. | ROS 2 and MoveIt 2 in simulation. |

[Video archive and MP4 downloads](docs/demos/) · [Contributions and AI assistance](docs/evidence/README.md#contributions)

## RoArm Lab

In [one simulated trial](experiments/M2-039/), the gripper was still **39.54 mm above the ball’s center** at closest approach. It opened widest **11 seconds later**. The fingers never touched the ball.

To examine height and timing together, I extended [Hugging Face LeLab](https://github.com/huggingface/leLab) with a local workspace for replay, prediction and calibration. RoArm Lab shows the recorded camera views alongside a 3D preview of the next five predicted steps. Hardware motion stays disabled.

**Single-step review** · [Open the annotated example](experiments/LELAB-006/)

In an archived frame, the largest predicted joint change was just 2.129°, yet the fixed finger was predicted to move down 16.5 mm. The review page shows both estimates before a user records a decision.

<details>
<summary>See the two camera views, joint changes and rounding warnings</summary>

![Single-step review of a recorded frame with physical motion disabled](docs/roarm-lab/step-review.png)

</details>

<table>
<tr>
<td width="50%" valign="top"><strong>3D joint preview</strong><br><a href="docs/roarm-lab/joint-preview.png"><img alt="Virtual joint controls and marked fingertips in the Calibration Center" src="docs/roarm-lab/joint-preview.png"></a><br>Check joint direction and finger position on a virtual arm.</td>
<td width="50%" valign="top"><strong>Grasp diagnostics</strong><br><a href="docs/roarm-lab/grasp-diagnostics.png"><img alt="Distance to the ball, gripper opening and lift at closest approach" src="docs/roarm-lab/grasp-diagnostics.png"></a><br>Compare the moment of closest approach with peak opening.</td>
</tr>
<tr>
<td width="50%" valign="top"><strong>Model comparison</strong><br><a href="docs/roarm-lab/model-comparison.png"><img alt="Matched simulation trials and historical model comparisons" src="docs/roarm-lab/model-comparison.png"></a><br>Compare checkpoints at the same six ball positions.</td>
<td width="50%" valign="top"><strong>Mechanical error analysis</strong><br><a href="docs/roarm-lab/kinematics.png"><img alt="Shoulder angle and estimated vertical motion during gripper activity" src="docs/roarm-lab/kinematics.png"></a><br>Estimate vertical motion from encoder readings and forward kinematics.</td>
</tr>
</table>

[RoArm Lab methods and checks](experiments/LELAB-005/) · [GPU inference](experiments/M2-041/) · [Observation timing](experiments/M2-040/)

## Hardware and training data

<p align="center">
  <a href="docs/hardware/images/02-workspace.jpg"><img src="docs/hardware/images/02-workspace.jpg" width="19%" alt="Robot arm, bench and targets"></a>
  <a href="docs/hardware/images/04-external-camera.jpg"><img src="docs/hardware/images/04-external-camera.jpg" width="35.6%" alt="Fixed RGB camera and mount"></a>
  <a href="docs/hardware/images/10-wrist.jpg"><img src="docs/hardware/images/10-wrist.jpg" width="25.1%" alt="Wrist camera above the gripper"></a>
  <a href="docs/hardware/images/06-paper-contact.webp"><img src="docs/hardware/images/06-paper-contact.webp" width="16%" alt="Contact material on the finger surfaces"></a>
</p>

I recorded 36 successful demonstrations by operating the RoArm-M3-S from my phone. Of the 35 episodes that passed screening, **23 supplied 6,621 training windows**. I reserved nine episodes for validation and three for historical testing.

Each window pairs fixed and wrist RGB images, six joint angles and a language instruction with five future joint displacements. Round six added supervision for the ball’s location and visibility in the wrist image. During evaluation, the policy had to infer the ball’s position from the images.

<details>
<summary>View the training and evaluation pipeline</summary>

![Recorded demonstrations, five-step predictions and closed-loop evaluation in Bullet](docs/evidence/round-six.svg)

</details>

[Hardware and camera mounts](docs/hardware/) · [Demonstration screening](experiments/M2-035/) · [Training method](experiments/M2-039/) · [ROS 2 setup](ROS2_ROARM.md)

## Experimental results

| Experiment | Finding |
|---|---|
| [Round seven · Open or hold?](experiments/M2-042/) | Round seven recognized 14 of 37 opening windows, compared with 15 for round six. Both opened incorrectly on seven holds. |
| [Opening gain · Bullet](experiments/M2-043/) | At 4× gain, round six opened at all six positions. Only B and E came within 50 mm. |
| [Gripper feedback · Bullet](experiments/M2-044/) | In 47 of 48 paired comparisons, restoring the gripper angle reduced drift more than restoring the wrist image. |
| [Stationary hardware · CAL-001](experiments/CAL-001/) | All 300 joint queries received replies. Only 177 had both images within 50 ms on the host clock. |
| [Round six · Red ball, six positions](experiments/M2-039/scenes.csv) | In Bullet, SmolVLA came within 50 mm of the ball center in two of six trials. |
| [Three colors, two baskets](docs/evidence/README.md#fine-tuning-and-prediction-error) | In the earlier simulated language task, SmolVLA never placed the requested ball in the correct basket. |
| [Prediction replay · EP-067](experiments/LELAB-005/) | In 19 of 383 windows, the modeled arm reached or crossed the nominal tabletop even though all five target positions of the tool center were above it. |
| [Controller check · LIBERO and MuJoCo](experiments/ROARM_LIBERO_001/) | A scripted controller with known poses placed a cube in a box. The open-gripper control failed. This separate task tested the simulator and its reward. |

**Next experiment.** The next proposed simulation starts with the fingers open and aligned around the ball. This isolates closure and lift before adding the approach. An autonomous grasp on the physical arm remains untested.

## Reproduce the analysis

From the repository root, run these checks with Python 3.9 or later. They use only the standard library.

```bash
python3 experiments/LELAB-006/verify.py
python3 experiments/M2-044/plot.py
python3 experiments/LELAB-005/verify.py
```

The [new checker](experiments/LELAB-006/verify.py) compares rounds six and seven, checks all 336 trajectory summaries and recomputes the camera pairing rate. The [figure script](experiments/M2-044/plot.py) rebuilds the plot above. The [earlier checker](experiments/LELAB-005/verify.py) covers 1,907 overlapping windows, six archived scenes and inference timings.

For a runnable simulator example, see [the separate CPU grasp task](examples/minimal_physics_grasp/). The local control interface, private recordings and model weights are outside this release.

[Research plan](docs/research-plan/) · [Experimental evidence](docs/evidence/) · [Experiment archive](experiments/)
