# Experiment archive

In simulation, SmolVLA brought the gripper close to the red ball but failed to grasp it. I tested how opening the fingers wider or earlier changed the approach.

## Follow the failed grasp

| Question | Observation | Evidence |
|---|---|---|
| When should the fingers open? | Both decisions were correct in 8 of 37 validation pairs for round six and 7 for round seven. | [R6](M2-039/) · [R7](M2-042/) |
| Would opening farther help? | At four times the positive gain, R6 opened at all six positions without a single pick. | [M2-043](M2-043/) |
| What changed after pre-opening? | Gripper feedback affected the path predicted for the other five joints. | [M2-044](M2-044/) |

The next question is whether the first five joints can bring the fingers to opposite sides of the ball before the gripper closes.

**Explore the records.** [Download the interactive guide](../docs/explorer.html) and open it in a browser. Select **03 Experiments** to search all 25 folders or filter the M2-044 comparison by model, ball position and noise draw.

[Six positions](../docs/hardware/) · [Training](../vla_project/) · [Simulation](../examples/) · [Research plan](../docs/research-plan/)

## Public experiments

Select an ID for the folder or a title for the primary evidence. Some reports cover multiple experiments. M2-030 covers M2-017 through M2-030. The early reports preserve their original working language.

| ID | Study | What to look for |
|---|---|---|
| [M2-002](M2-002/) | [Hand guidance](M2-002/report.md) | Why the unsupported arm could drop and why the test stopped. |
| [M2-007](M2-007/) | [Demonstration conversion](M2-007/code/convert.py) | Convert camera frames and joint feedback from an unloaded demonstration to LeRobot format. |
| [M2-008](M2-008/) | [Single-trajectory fine-tuning](M2-008/report.md) | Check the training pipeline on segments from one demonstration. |
| [M2-009](M2-009/) | [Action prediction](M2-009/report.md) | Compare learned actions with holding the current pose and extrapolating velocity. |
| [M2-011](M2-011/) | [Three colors and two baskets](M2-011/README.md) | Record six combinations of ball color and target basket. |
| [M2-013](M2-013/) | [First training run](M2-013/finished.json) | Inspect the first 1,000 updates and the frozen parameter check. |
| [M2-014](M2-014/) | [First-round analysis](M2-014/summary.json) | Check loss and task sampling over the course of training. |
| [M2-015](M2-015/) | [Release timing](M2-015/README.md) | Find out why filtering removed examples of opening during release. |
| [M2-016](M2-016/) | [Second training round](M2-016/reports/report.md) | Five-step error fell. None of 21 dynamics trials passed the full task. |
| [M2-030](M2-030/) | [From prediction to contact](M2-030/README.md) | Trace rounds of evaluation, dual-camera recording and physics tests from M2-017 through M2-030. |
| [M2-031](M2-031/) | [Controller comparison](M2-031/README.md) | Compare learned control, geometry and handoffs in 30 matched scenes. |
| [M2-035](M2-035/) | [Screening paired observations](M2-035/README.md) | Measure how timing rules change which demonstrations provide continuous action targets. |
| [M2-036](M2-036/) | [Action representation](M2-036/README.md) | Compare absolute and relative action targets during the fifth round. |
| [M2-037](M2-037/) | [Contact and placement](M2-037/README.md) | Track approach, contact, lift, hold and placement across six positions. |
| [M2-038](M2-038/) | [Placement criteria](M2-038/README.md) | The reference controller settled the ball inside the tray in 17 of 18 default runs. Nine passed every placement check. |
| [M2-039](M2-039/) | [Round six](M2-039/README.md) | The fingers opened farther during the rollout but did not enclose the ball. |
| [M2-040](M2-040/) | [Static hardware check](M2-040/README.md) | Only 12 of 26 joint replies had recent frames from both cameras. |
| [M2-041](M2-041/) | [Local inference speed](M2-041/README.md) | With a CUDA Graph, 13 of 30 calls finished in under 200 ms in the short test. |
| [M2-042](M2-042/) | [Round seven](M2-042/README.md) | On 37 matched pairs, round seven recognized one fewer opening than round six. |
| [M2-043](M2-043/) | [Gripper opening gain](M2-043/README.md) | At four times the positive gain, R6 opened at all six positions without picking up the ball. |
| [M2-044](M2-044/) | [Gripper feedback](M2-044/README.md) | Restoring the gripper angle reduced drift more than restoring the wrist image in 47 of 48 comparisons. |
| [CAL-001](CAL-001/) | [Dual-camera timing](CAL-001/README.md) | In a separate stationary check, 177 of 300 replies met the host timing criterion. |
| [LELAB-005](LELAB-005/) | [RoArm Lab replay](LELAB-005/README.md) | Check which contact risks a tool-center-only review misses. |
| [LELAB-006](LELAB-006/) | [Single-step review](LELAB-006/README.md) | Estimate the effect of the first prediction without sending a motion command. |
| [ROARM_LIBERO_001](ROARM_LIBERO_001/) | [LIBERO cube task](ROARM_LIBERO_001/README.md) | With known object poses, an inverse kinematics script placed the cube in the box. It stayed still for 2.2 seconds. |

[Project documentation](../docs/) · [Project home](../README.md)
