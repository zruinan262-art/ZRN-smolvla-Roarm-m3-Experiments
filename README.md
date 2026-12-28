# SmolVLA on a Low-Cost Robotic Arm

**Ruinan Zhang（张瑞楠）** · RoArm-M3-S · Vision-Language-Action Learning

I study why a robot arm can get close to a ball yet fail to grasp it. I recorded demonstrations with two RGB cameras, fine-tuned SmolVLA and built RoArm Lab to compare the model’s predictions with my movements.

[Watch Demo V3](https://youtu.be/Vr7XlM8OX38) · [Explore RoArm Lab](#roarm-lab) · [See the results](#experimental-results) · [Run the offline check](#reproduce-the-analysis)

| [V3 · Phone control](https://youtu.be/Vr7XlM8OX38) | [V2 · Teaching](https://youtu.be/gp4uGn0Yrf4) | [V1 · Planning](https://youtu.be/B2ZB2kDi4x4) |
|---|---|---|
| [![Two camera views during phone teleoperation](docs/demos/thumbnails/Demo_V3.png)](https://youtu.be/Vr7XlM8OX38) | [![Recording a demonstration with joint feedback](docs/demos/thumbnails/Demo_V2.png)](https://youtu.be/gp4uGn0Yrf4) | [![Simulated robot arm planning in RViz](docs/demos/thumbnails/Demo_V1.png)](https://youtu.be/B2ZB2kDi4x4) |
| Real arm, then geometric control in simulation. | Hand-guided recording on the real arm. | ROS 2 and MoveIt 2 in simulation. |

[Video archive and MP4 downloads](docs/demos/) · [Contributions and AI assistance](docs/evidence/README.md#contributions)

## RoArm Lab

In [one simulated trial](experiments/M2-039/), the gripper was still **39.54 mm above the ball’s center** at closest approach. It opened widest **11 seconds later**. The fingers never touched the ball.

To examine height and timing together, I extended [Hugging Face LeLab](https://github.com/huggingface/leLab) with a local workspace for replay, prediction and calibration. RoArm Lab shows the recorded camera views alongside a 3D preview of the next five predicted steps. Hardware motion stays disabled.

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
| [Round six · Red ball, six positions](experiments/M2-039/scenes.csv) | In Bullet, SmolVLA came within 50 mm of the ball center in two of six trials. It made no finger contact in any of the six. |
| [Three colors, two baskets](docs/evidence/README.md#fine-tuning-and-prediction-error) | In the earlier simulated language task, SmolVLA never placed the requested ball in the correct basket. |
| [Prediction replay · EP-067](experiments/LELAB-005/) | In 19 of 383 windows, the modeled arm reached or crossed the nominal tabletop even though all five target positions of the tool center were above it. Physical clearance remains unmeasured. |
| [Controller check · LIBERO and MuJoCo](experiments/ROARM_LIBERO_001/) | A scripted controller with known poses placed a cube in a box. The open-gripper control failed. This separate task tested the simulator and its reward. |

**Next experiment.** I plan to start with the fingers open and aligned around the ball in simulation. This isolates closure and lift before adding the approach. An autonomous grasp on the physical arm remains untested.

## Reproduce the analysis

From the repository root, run this check with Python 3 and its standard library.

```bash
python3 experiments/LELAB-005/verify.py
```

It reconstructs the summary of 1,907 overlapping windows, checks the six archived scenes and compares inference timings. The repository includes the [checker](experiments/LELAB-005/verify.py), [grouped clearance data](experiments/LELAB-005/clearance.csv) and [a separate CPU grasp example](examples/minimal_physics_grasp/). The local interface, private recordings and model weights are outside this release.

[Research plan](docs/research-plan/) · [Experimental evidence](docs/evidence/) · [Experiment archive](experiments/)
