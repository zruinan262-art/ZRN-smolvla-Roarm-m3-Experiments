# A minimal CPU grasp with Bullet

This example compiles the M2-030 **skin1** contact kernel, rebuilds collision hulls from seven repository STL meshes, integrates a free sphere under gravity, and rescans the simulated states. It starts with an open gripper above the ball. It exercises one geometric controller. It does not load SmolVLA, connect to hardware, replay a CSV or claim a hardware result.

## Quick start

Use a Linux CPU environment with Python 3.10, NumPy, g++ and Bullet development headers and libraries. The tested environment used Ubuntu 22.04, Python 3.10.12, NumPy 1.21.5, GCC 11 and libbullet-dev 3.06. On Debian or Ubuntu the system packages are `g++` and `libbullet-dev`. With those installed and a compatible Python environment, from this directory run

```sh
python3 run.py
python3 verify.py
python3 -m unittest -v test_physics test_integration
```

No network access or special environment variables are required. The simulator writes `grasp-output/trace.npz` and `grasp-output/metrics.json` relative to the current directory. For another trial, specify a new output path with `python3 run.py --out trial2`, then `python3 verify.py trial2`. The integration test accepts `GRASP_MESHES` for an isolated mesh directory. The regression suite uses `grasp-output` by default or a directory specified by `GRASP_OUTPUT`.

Reference output on the tested system

```text
PASS | lift 74.51 mm | hold 6.85 s | placed
```

The physical checks and numeric regression tolerances are separate. Compiler, architecture and Bullet version can affect contact dynamics. A different trajectory must still pass the physical checks. No fitted trajectory or randomness is injected into the deterministic reference run.

## Assets and conventions

The default [mesh directory](../../src/roarm_main/roarm_description/meshes/roarm_m3/) belongs to the existing [Waveshare workspace](https://github.com/waveshareteam/roarm_ws). Keep its upstream notices. For an isolated copy pass `--meshes DIR` with the same lawful binary STL files (base_link, link1 through link5 and gripper_link). The SHA-256 of every file is pinned in [config.json](config.json). The joint and visual transforms were extracted from the RoArm-M3 URDF. Coordinates are SI, local joint axes are Z and mesh vertices are converted from mm to m. The world table is at zero. The 74.1 mm base transform already includes mounting. The shoulder transform relative to that base is 61.9 mm.

This is a fixed experiment. Field names match the archived experiment. The ball radius (22.5 mm), gravity (9.81 m/s²), basket geometry and collision tolerances are in [contact.cpp](contact.cpp). A change of scale or object size requires a new evaluation protocol. The geometry candidate and contact parameters have not been calibrated on hardware.

| Setting | Interpretation |
|---|---|
| pt, box_mm, x, z | World ball and basket locations and local alignment offsets in mm |
| t, mu, K, D | Inner patch thickness in mm, effective friction, normal stiffness in N/m and damping in N·s/m |
| hz, it, mass | Solver frequency in Hz, iterations and ball mass in kg |
| force, torque, speed | Closing force target in N, J6 torque cap in N·m and closing speed in rad/s |
| gain, tilt, seed | Force controller gain in rad/(N·s), wrist tilt in radians, deterministic seed |

The arm imposes kinematic collision transforms subject to finite per-axis servo limits. The contact solver integrates the ball. Full coupled arm dynamics and real joint friction are outside this example. Free flight below −0.12 m/s with no contact invokes finer integration independently of controller labels. The solver has process-wide configuration, so run one scene at a time.

## Reading the trace

`a` is ordered at 240 Hz. Zero-based columns 0–5 are measured simulated joint angles (rad), 6–8 ball position (m), 9–11 velocity (m/s), 12 contact bits, 13 ball–arm penetration (m), 32 environmental penetration (m), 36–39 normal and tangential forces for each finger (N), 51 support bits, 58 J6 reaction torque, 59 non-pad body flag and 63 guard flags. Columns 64–66 are the fixed-finger link origin (mm), followed by nine rotation entries. `sub` contains free-flight substeps. `drive` stores servo torques and reaction terms. `y` contains joint references. Tests use modified copies in memory only to exercise failure cases.

The [evaluator](evaluate.py) separates physical grasp, release and settling from safety vetoes. Release time is the first loss of continuous lifted contact with corroborating opening. Hold duration includes moving transfer. Slip is the maximum displacement of the ball center in the fixed-finger frame since lift onset. See the [audit](../../experiments/M2-031/README.md) for limitations.

[Simulation examples](../) · [Project documentation](../../docs/)
