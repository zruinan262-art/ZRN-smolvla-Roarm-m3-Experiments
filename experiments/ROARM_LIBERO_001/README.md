# A custom RoArm task in LIBERO

[Overview](../../README.md) · [Ball-policy study](../M2-039/) · [Research plan](../../docs/research-plan/)

**December 27, 2026.** ROARM_MUJOCO_001 checked the standalone arm model. ROARM_LIBERO_001 registered a five-joint arm and integrated gripper with robosuite and defined a custom [BDDL task](task.bddl). The task uses a 32 mm red cube and a box. A scripted inverse kinematics controller uses known poses. The front and wrist cameras provide rendered views for inspection. Neither camera controls the trajectory.

## Matched controller check

| 25 Hz run | Steps | Peak lift | Final reward | Cumulative reward | Success |
|---|---:|---:|---:|---:|---|
| Close, lift and release | 318 | 93.076 mm | 1 | 41 | True |
| Keep the fingers open | 318 | 0 mm | 0 | 0 | False |

The successful run included 143 steps with two-pad contact, no table support and a lift above 20 mm. Success first occurred at step 278. The cube had to be inside the box, released and still for 0.6 s. The final **2.2 s** measures continuous stability **after release in the box**. This checks task mechanics and automated scoring. No SmolVLA policy participated. [Recorded summaries](results.csv)

## Wrist alignment · WRIST_OPT_001 / LIBERO_001

An offline estimate adjusted the wrist camera pose and focal length using finger silhouettes. From 109 candidates, 79 paired frames met the aperture range criterion. A complete episode belongs to just one group. Errors below are median pixel distances from automatic fingertip detections and median absolute horizontal gap errors. Each cell shows the original and fitted camera.

| Group | Frames | Fixed finger | Moving finger | Gap |
|---|---:|---:|---:|---:|
| Fit | 32 | 186.87 → 3.38 | 252.13 → 8.06 | 176 → 9 |
| Same-batch holdout | 26 | 187.22 → 2.46 | 242.00 → 8.54 | 152 → 6.50 |
| Different acquisition batch | 17 | 180.54 → 11.18 | 257.00 → 28.69 | 188 → 8 |
| Historical reference | 4 | 186.31 → 1.83 | 274.44 → 4.75 | 217 → 1.5 |

[Group statistics](wrist.csv). The holdout consists of five unseen episodes from the same mounting batch. The other batch retained larger errors. In two comparable historical ball views, red-region centroid discrepancies **increased** from 71.06 to 97.74 px and from 65.10 to 85.10 px. The ball coordinates were approximate. Occlusion and reflections affect the measurements.

The fitted parameters remain provisional. True camera intrinsics, distortion and hand–eye calibration are outstanding. The visual comparison used a separate geometry model, while the cube simulation retained simplified contact pads. Both 318-step logs were byte-identical before and after the camera change. That agreement is expected for an image-independent controller.

## Reproduction notes

The archived Python files implement the original cube test with portable paths. Use Python 3.10, MuJoCo 2.3.7, robosuite 1.4.0, BDDL 1.0.1, Gym 0.25.2, NumPy 1.23.5, SciPy, Pillow and OpenCV. Use a fresh writable directory for generated files.

1. Set `ROARM_LAB` to that directory. Place [LIBERO at the recorded revision](https://github.com/Lifelong-Robot-Learning/LIBERO/tree/8f1084e3132a39270c3a13ebe37270a43ece2a01) in `$ROARM_LAB/repo`. Install its dependencies and set up its path configuration in `$ROARM_LAB/config/config.yaml`.
2. Supply the [upstream MJCF](https://github.com/SamKo88927/armdoctor/blob/53b42c5b0c383fbe5113f09104601fd147d685df/src/armdoctor/robots/roarm_m3.xml) as `$ROARM_LAB/assets/roarm_m3/roarm_m3.xml`. The recorded SHA-256 is `ae104e39c94e931f1e6441c18ea1944b22b70104ab9852f42f4266c732f10e0c`. Respect upstream licenses. No external models or meshes are bundled.
3. From this directory, `python experiment.py evaluate` runs both controller conditions and writes results under `outputs/ROARM_LIBERO_001` in the lab directory. The optional `preview` mode requires an OpenGL rendering backend.

[Model conversion](model.py) · [Task and scoring](adapter.py) · [Controller](experiment.py) · [Original wrist rendering](wrist.py). This source snapshot excludes the real camera frames and private fitting workspace. The public path adaptations received static checks only.

[Experiment archive](../) · [Project documentation](../../docs/)
