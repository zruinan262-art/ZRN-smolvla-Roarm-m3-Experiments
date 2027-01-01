# CAL-001 · Which observations can be used together?

[Overview](../../README.md) · [Earlier timing check](../M2-040/) · [Static timing summary](timing.csv) · [Single-step review](../LELAB-006/)

**January 1, 2027 · Physical arm, stationary.** All 300 joint queries returned a complete reply. Only 177 replies had a recent frame from each camera. No movement commands were sent during this check.

## Camera age at joint feedback

For each reply the host selected previously delivered, non-repeated images. Each camera timestamp had to fall within the 50 ms preceding host receipt of the reply. This measures data availability. Sensor exposure times and individual servo sample times remain unknown.

| Measure | Previous short check | 60-second repeat |
|---|---:|---:|
| Joint replies | 26/26 | 300/300 |
| Host rate | 4.996 Hz | 5.000 Hz |
| Wrist stream | 8.31 fps | 12.47 fps |
| Both frames within 50 ms | 12/26 | 177/300 |
| Qualifying share | 46.2% | 59.0% |

The front stream averaged 29.84 fps. The 95th percentile of the reply interval was 206.15 ms. Among qualifying pairs, the 95th percentile of the time difference between the two images was 26.11 ms. The two sessions differed in duration and setup. They cannot isolate the cause of the rate change.

## Can another arm's camera calibration transfer?

I checked ten held-out front images and eight wrist images of a 19 mm checkerboard. For each frame I used 27 alternating inner corners to estimate board pose and the other 27 to measure reprojection error. I repeated the calculation with two [published camera profiles](https://github.com/shaynezhou037-ship-it/RoArm-M3/blob/2212e4f1664525b8965a097a95387b6a46949fd9/active/camera_board_calibration/MANIFEST.md), trying width-matched cropping and independent axis scaling.

| View | Validation points | Local RMS | Lowest external RMS |
|---|---:|---:|---:|
| Front | 270 | 1.290 px | 4.912 px |
| Wrist | 216 | 1.133 px | 3.386 px |

I retained the local intrinsics. The external lenses and mounts were not verified as identical. These are image-plane errors. They do not establish a robot-frame grasp tolerance or a multi-pose hand–eye calibration.

## Limits of the current reference

A 40 mm ball supplied one reference for the gripper at a particular opening. The reference does not define the opening curve or the grasp center at every joint angle. The fixed-finger displacement in the review screen is a separate kinematic estimate. Physical motion and autonomous grasping remain unverified.

[Experiment archive](../) · [Project documentation](../../docs/)
