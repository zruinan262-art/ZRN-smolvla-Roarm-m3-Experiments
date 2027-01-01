# RoArm Lab · What can we verify before the arm moves?

[Overview](../../README.md) · [Input timing](../M2-040/) · [Inference benchmark](../M2-041/) · [Research plan](../../docs/research-plan/)

**December 28, 2026 · LELAB-001 through LELAB-005.** I connected the frozen round-six SmolVLA model to a local extension of Hugging Face LeLab. The extension reproduced all 420 reference targets across 14 windows. In a separate replay, **19 of 22 windows** with a sampled mesh at or below the nominal tabletop would have escaped a test of the five target tool points alone.

## From two camera views to five targets

| Stage | What changed | How I checked it |
|---|---|---|
| LELAB-001 | Kept the [upstream LeLab snapshot](https://github.com/huggingface/leLab/tree/1dcaf4204156b23a26cd4f464a63657b5b4a225d) separate from the development copy. | Its [dependency file](https://github.com/huggingface/leLab/blob/1dcaf4204156b23a26cd4f464a63657b5b4a225d/pyproject.toml) selects LeRobot 0.7.0. The existing inference worker retained 0.6.2. |
| LELAB-002 | Added model management, paired images, a timeline and single or continuous offline prediction. | A browser reload reused the resident worker. I compared targets and displacements with [CG2](../M2-041/). |
| LELAB-003 | Linked saved predictions to the corresponding human demonstration and static image-pair audit. | Reviewed 383 EP-067 windows without running the model again. |
| LELAB-004 | Added 3D interpolation, joint errors, demonstration review and prediction on recorded inputs. | Each new observation comes from the recording. A predicted target never becomes the next observed state. |
| LELAB-005 | Added approach diagnostics and the Calibration Center. | Checked joint conventions, gripper measurements, plane fitting, link clearance, versioned profiles and 24 hardware acceptance items. |

The local extension has no motion dispatch path. This archive contains the methods, aggregate results and a small offline checker. The private camera recordings, trajectories, model files and local application stay outside this release.

## Did the interface change the prediction?

For each of 14 archived inputs I held the initial noise fixed and compared five steps across six axes. All 420 displacements and 420 absolute targets matched the saved CG2 values exactly. No displacement changed sign. Each of the five steps uses the same starting state. The decoder adds each predicted displacement to that state once.

Agreement with the inference worker leaves a separate question about agreement with the demonstrator. The mean absolute error against recorded targets was **1.448°**, including **3.080° at the shoulder** and **2.935° at the gripper**. Three examples from EP-067 show why phase matters.

| Phase | Joint | Predicted change at step 5 | Recorded change at step 5 |
|---|---|---:|---:|
| Approach | J6 gripper | −8.944° | 0.000° |
| Closure | J6 gripper | −1.368° | −14.502° |
| Lift | J2 shoulder | −0.154° | −13.975° |

These are selected validation windows. The separate 383-window EP-067 batch had a mean absolute error of 0.946° with equal weight per window, step and joint. Neither comparison estimates grasp success.

## What a tool-point check misses

![In 383 predictions, 22 sampled meshes reached the nominal plane. Only 3 of those windows had a nonpositive target tool point.](clearance.svg)

In the **14-window reference batch**, EP-023 slot 98 requested a J6 angle of 1.504827 rad at step four. This exceeded the historical URDF limit of 1.5 rad. The interface retained the original value and flagged it. The worst geometric intersection in that batch occurred at a different observation, EP-023 slot 407.

In the **383-window prediction batch**, no target exceeded a nominal joint limit. The minimum sampled clearance was −6.692 mm at EP-067 slot 513. For 19 of the 22 flagged windows, the tool center point (TCP) was above the plane at all five targets. This comparison changes both the geometry and the sampled times. It cannot separate the effect of checking other links from the effect of checking the start and intermediate poses.

| Five-step windows | Count | Outside joint range | Sampled mesh ≤ 0 | Lower bound ≤ 0 | Mesh ≤ 0 with all target TCPs above |
|---|---:|---:|---:|---:|---:|
| Reference predictions | 14 | 1 | 6 | 6 | 1 |
| EP-067 predictions | 383 | 0 | 22 | 27 | 19 |
| EP-067 demonstration | 383 | 0 | 16 | 27 | 16 |
| EP-020 demonstration | 316 | 0 | 79 | 79 | 37 |
| EP-021 demonstration | 417 | 0 | 124 | 125 | 55 |
| EP-023 demonstration | 394 | 0 | 32 | 32 | 1 |

**Method.** Across 1,907 overlapping windows, I evaluated 86,579 poses using the nominal URDF frame and a horizontal plane at zero height. I included the starting pose and linearly interpolated joint angles between successive poses. For each moving link I took the smallest signed plane distance over its mesh vertices. The fixed base was accounted for separately.

Each segment used 8 to 240 equal intervals. For each link, I bounded the distance to the nearest sample by summing the absolute joint rotations times their conservative downstream radii and dividing by twice the interval count. Subtracting this margin from the sampled minimum gives a lower bound. A nonpositive bound with positive samples leaves the segment unresolved. The five such windows in the EP-067 prediction batch are counted separately in the figure.

These diagnostics depend on the assumed plane, geometry and path. The true tabletop, mount, contact padding, tracking error and stopping distance remain uncertain. Counts include repeated observations across batches and cannot be interpreted as physical collision rates.

## Did the gripper open in time?

I revisited the [six round-six Bullet trials](../M2-039/scenes.csv). At E the tool came within 43.49 mm of the ball center. At that instant its vertical offset was +39.54 mm and J6 was open by 5.43°. The largest J6 angle occurred 11 seconds later. The episode ended without contact. The peak may belong to a different task phase, so the timing alone cannot identify the cause. These are archived simulation results.

## What remains unverified

- **Mapping.** I checked 14,595 historical feedback frames and 46,000 future joint vectors from 6,621 training and 2,579 validation windows. Applying the raw gripper conversion twice changed J6 in all 14,595 frames in a fault-injection test. The raw angle g maps to the model opening angle π − g. The SDK already applies this conversion. The archived decoder passed the single-conversion check. Physical directions and zero offsets still need measurement.
- **Gripper and geometry.** The center separates fingertip spacing from pad spacing and opening from closing. A real angle-to-width curve needs repeated measurements. Recomputing 24,465 archived poses also showed that the full wrist link reached lower than the fixed-finger subset in 1,521 poses.
- **Mechanical error.** Of 163 recorded gripper starts, only 12 followed positive shoulder motion and five followed negative motion. The rest had no measured change or lacked direction data. The [forward-kinematic drop](../M2-039/) cannot establish physical deflection or backlash without command logs and an external reference.
- **Acceptance.** The local software passed 21 backend tests and 109 browser checks. Zero of the 24 hardware items have independent physical sign-off. Joint freshness, stopping behavior and measured clearance remain open. Hardware motion is locked. No autonomous grasp has been attempted.

## Check the public aggregates

Run `python3 experiments/LELAB-005/verify.py` from the repository root. It uses the Python standard library to reconstruct the table from [grouped flags](clearance.csv), cross-check the [earlier scene counts](../M2-039/scenes.csv) and recompute the [latency ratios](../M2-041/benchmark.csv). Each flag is one when its condition occurred anywhere in a window. The TCP flag covers only the five targets. The mesh and lower-bound flags include all segments. Rows count observed combinations, so adding the flag columns would double-count windows.

The checker verifies the published arithmetic. Re-running the model, geometric sweep or camera pairing requires the original local inputs.

[Experiment archive](../) · [Project documentation](../../docs/)
