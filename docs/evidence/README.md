# From a demonstration to a physical test

[Overview](../../README.md) · [Hardware](../hardware/README.md) · [Evaluation protocol](../../experiments/M2-031/README.md)

## ROS 2 and robot control

[![RViz planning scene and object detections](planning.jpg)](../demos/Demo_V1.mp4)

Demo V1 at 136 s shows the ROS 2 and MoveIt 2 simulation in RViz. Here the planner has an explicit scene representation. The later standalone policy has to choose joint targets from images, joint feedback and an instruction.

## Dual-camera data collection

[![Paired global and wrist observations during phone teleoperation](paired.jpg)](../demos/Demo_V3.mp4)

Demo V3 at 17 s shows EP-000011. The fixed view gives the arm's position relative to the basket. The red ball occupies much of the wrist view, where a finger also obscures its edge. This motivates a controlled comparison of camera inputs. A single image pair cannot establish a performance benefit.

## Dataset construction

[![Earlier recording interface with joint feedback](teaching.jpg)](../demos/Demo_V2.mp4)

Demo V2 at 32 s shows the earlier hand-guided setup. Its adjacent panels do not establish two independent camera streams. In the later phone study the pipeline pairs two images with joint feedback and labels each valid transition with the next observed joint vector. A gap breaks the sequence. The [12-episode audit](../../experiments/M2-030/episodes.csv) records the resulting counts by split.

## SmolVLA fine-tuning

![Training histories in three rounds](loss.svg)

Each panel shows a trailing mean within a run. Sampling, weighting and stopping rules changed between rounds, so loss values and vertical scales should be read within each panel. The [common evaluation](../../experiments/M2-031/figures/02_offline.svg) compares checkpoints on the same 352 five-step windows.

![Observed and predicted joint angles for one moving window](window.svg)

The first point is the observed state. The following five points compare recorded next states with predictions from the same starting observation. Window 245 is the median by peak joint displacement among 175 windows exceeding 5° in at least one joint. Selection used recorded motion alone. The trace illustrates one second of prediction, without feedback.

## Closed-loop evaluation and failure analysis

| Loss of contact | Geometric transfer | Standalone policy |
|---|---|---|
| [![Ball on the table](drop.jpg)](drop.jpg) | [![Ball between the fingers above the table](lift.jpg)](lift.jpg) | [![Arm above the ball](policy.jpg)](policy.jpg) |
| transfer0 · 6.6 s | motor0 · 9.0 s | V16pure · 10.0 s |

These M2-030 stills use video time. In transfer0 bilateral contact lasted 0.40 s without a qualifying lift. In motor0 the geometric controller lifted the ball by 73.33 mm. In V16pure the closest TCP distance was 108.38 mm. Drive and contact conditions differ across these examples. For a controlled comparison see the [paired study](../../experiments/M2-031/README.md) and the [friction experiment](../../experiments/M2-031/figures/05_friction.svg).

## Physics-based simulation and the hardware gap

| External photograph | Bullet simulation |
|---|---|
| [![Physical gripper at tabletop height](../hardware/images/08-side.jpg)](../hardware/README.md) | [![Simulated transfer](transfer.jpg)](../demos/Demo_V3.mp4) |

The photograph and Demo V3 at 56 s show different moments in different scenes. Compare the mount and approach angle, not pixel positions. The [episode-level geometry comparison](../../experiments/M2-031/figures/04_episodes.svg) quantifies how changing the shoulder reference affects replay. A lower median penetration still leaves substantial outliers.

## Sources and scope

The images above are stills from the three archived demos and M2-030 videos 01, 03 and 05, plus the hardware photograph. The [historical trial table](../../experiments/M2-030/trials.csv) and [evaluation audit](../../experiments/M2-031/audit.md) distinguish measured events from acceptance decisions. To regenerate the two charts, run `python plot.py PATH_TO_RUNS` in this directory with NumPy and Matplotlib. This requires the local M2-013, M2-016 and M2-018 metric logs and M2-019 common.npz. The public repository includes derived figures and summary tables. Private recordings and full prediction arrays remain outside it.
