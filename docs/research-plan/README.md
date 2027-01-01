# Research Plan: Robust Manipulation with Vision-Language-Action Models

[Project overview](../../README.md) · [Round six](../../experiments/M2-039/) · [Custom LIBERO environment](../../experiments/ROARM_LIBERO_001/)

**Research goal.** Improve grasp success and alignment precision on low-cost arms, then measure how much of that capability transfers to other robots and policies.

**Starting point, December 27, 2026.** The current SmolVLA policy learns by imitation. In six matched Bullet trials it reached the 50 mm region twice and made no contact. A conventional controller completed a separate cube task in MuJoCo. The curriculum and all seven steps below are planned. At that point neither reinforcement learning reproduction nor round-seven training had started.

**January 1 update.** [Round seven](../../experiments/M2-042/) is complete. I retained round six as a comparison after the [opening gain](../../experiments/M2-043/) and [trajectory](../../experiments/M2-044/) experiments. The curriculum remains a proposal. [Stationary calibration](../../experiments/CAL-001/) and [archived review](../../experiments/LELAB-006/) are separate hardware preparation steps.

The next alignment study asks whether the first five joints can position the fingers on opposite sides of the red ball before closure. For the first supervised hardware trial, I plan to use the R6 policy with the ball in a fixed position and an operator present. Physical motion requires completed calibration and safety checks.

## First milestone and curriculum

The immediate goal is an independent red-ball grasp in simulation. Both fingers must sustain credible contact, the ball must clear its support by at least 20 mm and the policy must hold it there for at least two continuous seconds. The existing safety and penetration checks apply. Transport and placement can wait.

Each level specifies its initial conditions. A preset pose applies only at reset. After reset the policy chooses all actions from the two RGB views, joint feedback and instruction. Report each level separately, including failed trials and safety vetoes. A grasp from an aligned start establishes only the skills required at that level.

| Planned level | Starting condition | What the policy must do |
|---|---|---|
| 0 | Ball at E, near center. Fingers open and aligned around it. | Close, lift and hold. |
| 1 | Ball at E. Start nearby with the gripper open and offset. | Align, close, lift and hold. |
| 2 | Fixed ball. Standard open-gripper pose. | Approach and complete the grasp. |
| 3 | Fixed ball. Standard natural pose. | Initiate opening and complete the grasp. |
| 4 | Same fixed task with a basket. | Grasp, transport, release and leave the ball stable in the basket. |
| 5 | Randomized positions across the six cells. | Grasp reliably across the grid. Score placement separately. |
| 6 | Positions withheld from training and tuning. | Generalize to unseen locations. |

## Planned execution order

1. Use the frozen round-six checkpoint at step 1,821 to evaluate Levels 0 and 1 at E. Record the first failed stage in each trial.
2. Move the target while holding the initial joint state and noise seeds fixed. Measure whether the predicted motion follows the visual displacement.
3. Use the LIBERO controller to generate labeled simulation demonstrations. Validate contact and keep cube and ball tasks distinct.
4. Calibrate CAM-002 intrinsics, lens distortion and the camera-to-hand transform with physical references.
5. Use the observed failure stage and round-seven comparison to decide whether further imitation training is warranted.
6. Progress through harder closed-loop tasks, keeping a separate score for each starting condition.
7. Conduct supervised physical trials only after safety review and explicit authorization.

The sequence reserves no experiment IDs. Assign run IDs in the project register when work begins.

## Research directions

### 1. Demonstration and Automated Data Collection

I began with hand-guided teaching on one arm and now use a phone-based web interface. I will retain phone teleoperation for human demonstrations, especially recoveries that a scripted path may miss. A conventional controller will first generate **simulation expert demonstrations** under verified contact conditions. **Automated physical demonstrations** require a separate safety review, repeatable hardware grasping and verified sensing. Store the source, controller, scene and outcome with each episode. Split by episode before fitting normalization or sampling windows.

### 2. Multi-Objective Reinforcement Learning

I plan to reproduce WVS-SPMORL research on single-policy multi-objective reinforcement learning (SPMORL). The three objectives are to maximize grasp success, minimize alignment error and minimize execution time. Success and precision take priority. A slower policy is acceptable when it improves either without sacrificing the other.

I will vary objective preferences, estimate the Pareto front and compare hypervolume using common objective scaling and a fixed reference point. Evaluate execution time alongside failure rates so a quick failure earns no advantage. Review trajectories for redundant motions, unproductive pauses and operator mistakes. Preserve corrective movements that prevent slips or recover alignment. Reproduction and policy training remain future work.

### 3. Transfer Learning and Robustness

Change one platform component at a time. Transfer a policy to a different arm, then compare VLA models on a common task. Measure retained success and precision before adaptation and the additional demonstrations needed to recover performance. Test sensitivity to camera displacement and action bias with held-out positions.

### 4. Algorithmic Compensation for Mechanical Errors

First identify backlash, gravity-induced sag, structural compliance, servo zero offsets and accumulated positioning error. Synchronize button events, commanded targets and feedback across different reaches. Use these measurements to distinguish commanded changes from mechanical deflection. Evaluate compensation only after identifying a reproducible source of error.

### 5. Gripper Design and Hardware Adaptation

Compare gripper geometries and contact materials under matched object poses, approach errors and loads. Record grasp success, slip during the hold and the largest offset that still permits a stable grasp. Keep changes to the mechanical design separate from policy adaptation in the records.

[Project documentation](../) · [Project home](../../README.md)
