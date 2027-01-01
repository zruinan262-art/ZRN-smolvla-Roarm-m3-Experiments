# RoArm Lab

I built this local experiment platform on [Hugging Face LeLab](https://github.com/huggingface/leLab). It brings the two camera views, joint angles and predicted motion together.

## Review one action

The model predicts five targets. For this review I inspect the first target and estimate which way the tool would move. The review uses recorded observations and sends no commands to the robot.

![Reviewing the first prediction](step-review.png)

| View | What to inspect |
|---|---|
| [Joint preview](joint-preview.png) | How joint angles affect the fingers and tool center. |
| [Grasp diagnostics](grasp-diagnostics.png) | Distance, opening and lift during an attempt. |
| [Model comparison](model-comparison.png) | Different checkpoints at the same six positions. |
| [Mechanical error](kinematics.png) | Estimated vertical displacement as the gripper moves. |

The screenshots, methods and checks are public. The full application remains local. Physical motion requires completed calibration and safety checks.

[Replay](../../experiments/LELAB-005/) · [Single-step review](../../experiments/LELAB-006/) · [Timing](../../experiments/CAL-001/)

[Project documentation](../) · [Project home](../../README.md)
