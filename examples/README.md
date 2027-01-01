# Simulation examples

In this Bullet simulation, a geometric controller uses the known ball position to pick up the red ball and place it in the tray. The example tests contact, lift, release and settling without running SmolVLA.

![Red-ball pickup in Bullet](../docs/quickstart/bullet.jpg)

## Run the CPU example

Install the [dependencies](minimal_physics_grasp/) on Ubuntu 22.04, then start at the repository root.

```bash
(
  cd examples/minimal_physics_grasp &&
  python3 run.py &&
  python3 verify.py
)
```

Read `trace.npz` and `metrics.json` in the example’s `grasp-output/` directory. The recorded reference lifted the ball 74.51 mm, held it for 6.85 seconds and placed it in the tray. For another run, use a new directory for both commands, such as `python3 run.py --out trial2` and `python3 verify.py trial2`.

[Contact solver](minimal_physics_grasp/contact.cpp) · [Scoring](minimal_physics_grasp/evaluate.py) · [Reference values](minimal_physics_grasp/expected_results.json)

## Related scenes

| Scene | Action source | What to inspect |
|---|---|---|
| [ROS 2 and RViz](../src/) | Joint sliders and MoveIt 2 planning | Joint axes, links and paths. |
| [Bullet replay](../experiments/M2-037/) | Saved model targets | Approach and contact without repeating inference. |
| [Closed-loop trials](../experiments/M2-044/) | SmolVLA predictions from images and joints | The influence of gripper feedback on the approach. |
| [MuJoCo and LIBERO](../experiments/ROARM_LIBERO_001/) | Scripted inverse kinematics using known poses | Whether the cube settles in the box after release. |

![Cube task in LIBERO](../docs/quickstart/libero.jpg)

The geometric and scripted demonstrations succeeded in their respective tasks. The learned policy has yet to pick up the red ball independently.

[Controller comparison](../experiments/M2-031/) · [Reproduction steps](../README.md#reproduce-the-analysis)

[Project documentation](../docs/) · [Project home](../README.md)
