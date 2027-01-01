# From demonstrations to model predictions

I recorded pick-and-place demonstrations by guiding the arm by hand or controlling it with a phone. The fixed camera records the workbench. The wrist camera shows the space between the fingers. Given both camera views, the six joint angles and a task instruction, the [round-six model](../experiments/M2-039/) predicts five successive changes in joint angles.

![Dual-camera replay](../docs/quickstart/opencv.png)

## Demonstration selection

The 36 successful recordings include 24 from the six-position grid. I quarantined EP-049 and kept whole episodes together. I reserved collection group eight for a future independent test.

| Split | Demonstrations | Purpose |
|---|---:|---|
| Training | 23 | Update the policy parameters. |
| Validation | 9 | Compare checkpoints and select a model. |
| Historical diagnostics | 3 | Revisit earlier failures. |

Round six requires a valid image pair at the current observation and five subsequent joint readings. This produced 6,621 training windows from the same episodes. Neighboring windows can overlap.

[Screening](../experiments/M2-035/screening.csv) · [Episode splits](../experiments/M2-036/) · [Window rules](../experiments/M2-039/)

## Seven training rounds

| Round | Question | Evidence |
|---|---|---|
| R1 | Could the policy learn six color and basket combinations? | [Training](../experiments/M2-013/finished.json) · [Analysis](../experiments/M2-014/summary.json) |
| R2 | How did recovering release examples affect prediction and grasping? | [Report](../experiments/M2-016/reports/report.md) |
| R3 | Did lower offline error transfer to contact dynamics? | [Trials](../experiments/M2-030/) · [Code](smolvla/m2_018/) |
| R4 | How did the front, wrist and combined views compare? | [View comparison](../experiments/M2-035/round4.csv) |
| R5 | How did absolute and relative joint targets compare? | [Action representation](../experiments/M2-036/) |
| R6 | Could improved window selection and wrist supervision help the gripper open in time? | [Training components](../experiments/M2-039/round6.py) · [Selection](../experiments/M2-039/validation.csv) |
| R7 | Could the policy distinguish opening from holding at similar poses? | [Validation pairs](../experiments/M2-042/pairs.csv) |

Both R6 and R7 used step 1,821. Round seven showed no clear improvement, so R6 remains the reference.

## Code map

| Stage | Source |
|---|---|
| Capture | [Camera tools](m3s/camera/) · [Phone demonstrations](m3s/phone_demo.py) · [Paired views](smolvla/m2_024/pair24.py) |
| Preparation | [Early LeRobot conversion](../experiments/M2-007/code/convert.py) · [Timing rules](../experiments/M2-035/causal.py) |
| Review | [Early simulation inference](smolvla/m2_030/infer30.py) · [R6 static checks](../experiments/M2-040/) · [Offline checks](../experiments/LELAB-006/verify.py) |
| Tools | [Action validation](app/control.py) · [Configuration](config/single_arm.json) · [Camera tests](m3s/camera/test_offline.py) |

The public repository includes summaries and selected code. Raw demonstrations, R6 and R7 weights and the full RoArm Lab app remain local. The early inference script targets the M2-016 and M2-018 models. All six calibration fields in the hardware template are unset. Motion requires calibration and safety checks.

[Current quick start](../docs/quickstart/) · [Development history](../archive/)

[Project documentation](../docs/) · [Project home](../README.md)

<details>
<summary>Development index · December 2026</summary>

[Original notes in Chinese](https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments/blob/f3fe4ccf34bb4b0e9aa0e7fc55120c42b8980cd3/vla_project/README.md)

## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[Final project index](outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/01_PROJECT_OVERVIEW.md)

## DAY-CLOSE-20261209-001 · Standalone SmolVLA study

[Completion and acceptance records](smolvla/records/DAY-CLOSE-20261209-001.md) · [Development log for December 9, 2026](daily_logs/2026-12-09.md)

## DAY-CLOSE-20261205 · Project status on December 5

Development of Demo V1 was frozen at ACC-005. Recording and archiving were scheduled for December 6, 2026. Demo V2 was awaiting the DEMO2-001 baseline review.

[Daily archive and scope of evidence](daily_logs/2026-12-05.md)

---

## Original plan for dual-arm manipulation

The VLA-15D project was scheduled for November 30 through December 14, 2026. Hardware delivery was expected on December 6.

The original plan called for two RoArm-M3-S arms to grasp objects and perform other actions from language instructions. It began with one arm and progressed to independent, alternating and cooperative motion. The planned work covered collection, fine-tuning, inference and deployment, with a three-to-five-minute demo and supporting documentation.

[Learning archive](../archive/learning_records/INDEX.md) · [Original plan](PROJECT_PLAN.md) · [Task at the time](NEXT_TASK.md) · [Presentation report](report/README.md)

- [PROGRESS](PROGRESS.md)
- [ARCHITECTURE](ARCHITECTURE.md)
- [HARDWARE](HARDWARE.md)
- [ENVIRONMENT](ENVIRONMENT.md)
- [EXPERIMENTS](EXPERIMENTS.md)
- [DATASET](DATASET.md)
- [TRAINING](TRAINING.md)
- [DEPLOYMENT](DEPLOYMENT.md)
- [ERRORS](ERRORS.md)
- [SAFETY](SAFETY.md)
- [RESULTS](RESULTS.md)

</details>
