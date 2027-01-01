# M2-039 · Can the policy open the gripper in time?

[Overview](../../README.md) · [Earlier supervision audit](../M2-038/) · [Research plan](../../docs/research-plan/)

**December 27, 2026.** The round-six policy opened farther over the full rollout, but the ball never entered the space between the fingers. Neither policy grasped the ball. Several changes were introduced together, so the results do not isolate the effect of geometry supervision.

## Paired Bullet trials

Each model ran once at A–F under condition 0 of [M2-037](../M2-037/), with matching starting poses, object locations and noise seeds. These six trials per policy form a separate comparison from the earlier 18-scene evaluation. Read the [per-scene records](scenes.csv) alongside the [controller-independent scorer](../../examples/minimal_physics_grasp/evaluate.py).

| Event | Round 5 C, step 1,137 | Round 6, step 1,821 |
|---|---:|---:|
| Effective opening | 1/6 | 1/6 |
| Tool center within 50 mm of ball center | 2/6 | 2/6 |
| Finger contact | 1/6 | 0/6 |
| Two-finger contact | 0/6 | 0/6 |
| Stable contact | 0/6 | 0/6 |
| Unsupported lift of at least 20 mm | 0/6 | 0/6 |
| Accepted independent grasp | 0/6 | 0/6 |
| Accepted placement | 0/6 | 0/6 |

Effective opening requires a five-action block starting at J6 ≤10° and ending more than 5° higher. This measures initiation. It does not guarantee clearance for the 45 mm ball. Contact counts include physical events in vetoed trials. A grasp requires sustained bilateral contact, unsupported lift for two seconds, active closure and all safety checks.

The median peak opening before closest approach rose from 4.23° to **5.92°**. Across the entire 24 seconds it rose from 4.82° to 16.74°. At D the policy reached 48.92° only after its closest approach. At B and E it came within 41.03 and 43.49 mm, respectively, without contact. At A–C the requested J6 fell below its lower limit. The execution guard remained active and the evaluator rejected these trials. Earlier opening and better fingertip alignment remain the priorities.

## Training and selection

- **Data.** Preserve the episode split, exclude EP-049 and leave the future independent group untouched. R2Q requires two valid images at decision time and five continuous future joint readings in the same episode. Future images are unnecessary. This increased training coverage from 1,515 to 6,621 windows, with 2,579 validation windows. Each target is relative to the same current state.
- **Model.** Initialize from round-five C and retain its normalization. Freeze the vision-language backbone. A zero-initialized shared residual modifies the 64 wrist value tokens after frozen key/value caching. The action expert sees the modified values. A training-only head estimates normalized ball offsets and visibility. No external localization steers actions.
- **Label quality.** Inspect 24 training frames for the fixed fingertip and 240 stratified overlays for segmentation. Exclude the divergent EP-046 view from both auxiliary losses while keeping action targets. Position was usable in 861 windows and visibility in 6,217. These automatic labels lack independent human validation.
- **Optimization.** CPU FP32, AdamW, batch four, cosine decay, initial learning rates 0.00001 for the expert and 0.0004 for the added modules. Each pass covers every window plus 663 extra draws emphasizing opening, approach, alignment, closure, lift and release. Two passes yielded 14,568 exposures and 3,642 updates with 100% unique coverage. A resumed segment reproduced 29 logged losses without double counting.
- **Checks.** The untrained residual preserved actions exactly. On the gradient check batch, action, position and visibility produced nonzero shared projection gradient norms of 0.630, 0.109 and 0.268 before weighting. Smooth L1 and binary cross entropy were weighted by 0.10 and 0.02, respectively, each normalized by its own valid count.

The [validation table](validation.csv) records four checkpoints on the same 194-window panel drawn from nine episodes. Minimize 0.35 times six-axis MAE plus 0.15 times stationary drift plus 0.50 times the mean event penalty. For opening, closing and release, that penalty is endpoint J6 MAE in degrees plus three times the wrong-direction fraction. Step 1,821 won before simulation. It predicted an average opening of 5.53° against 10.73° demonstrated, and closure of −1.10° against −8.50°.

[Training components](round6.py) include the residual, automatic labeler, stage classification, sampler and loss. The labeler expects the padded 256 × 256 RGB wrist crop. Apply episode exclusions before loss computation. The packed cache uses the original two-camera token order. The public extract omits the private data loader, local dashboard, checkpoint files and raw trajectories. The local dashboard tracks training, loss, six-cell outcomes and synchronized replay.

## Shoulder motion during gripper activity

A separate diagnostic used 36 successful and 21 failed recordings. Following 0.4 s of near-stillness, J6 had to change by at least 1° on the first step and 5° over 0.6 s, with each other joint staying within 1.5° of its starting angle. The fixed-link reference avoids counting moving-finger rotation as vertical displacement.

Forward kinematics estimated a drop above 0.1 mm in **150 of 163** onsets. The median drop was **3.26 mm**, rising to 5.15 mm at horizontal reaches of at least 350 mm. J2 increased in 144 cases. These are repeated events within episodes. They do not identify isolated button presses.

In the Waveshare example dated 2026-07-01, the idle handler refreshes joint targets from feedback and the active joint-mode handler writes all seven servo positions. See `RoArm-M3_module.h`, lines 625–642, 825–836, 1258–1273 and 1402–1427. The normal key path showed no repeated torque cycling. The installed version remains unverified. A loaded pose may become the next target, but proving that mechanism requires synchronized button, command and feedback logs. No compensation was applied.

[Experiment archive](../) · [Project documentation](../../docs/)
