# RoArm-M3-S experimental platform

[Research overview](../../README.md) · [Recorded demonstrations](../demos/README.md) · [Paired simulations](../../experiments/M2-031/README.md)

The fixed camera covers the workbench. The wrist camera shows the ball relative to the fingers. When recording demonstrations, I match the two views to the six joint readings using host timestamps.

![Workbench, cameras and finger contact surfaces](images/RoArm_Hardware.png)

## Six ball positions in Bullet

Each trial starts with one red ball. D, E and F are closer to the base. A, B and C are farther away. I estimated these locations from the demonstrations. Their physical positions still need calibration.

![Perspective and top views of the six simulated positions](images/RoArm_Bullet.png)

[Simulation coordinates](../../experiments/M2-037/scenes.json) · [Robot model](../../src/)

## External camera views

These external views document the apparatus and a contact pose. The operator moved the recording camera around the arm. The clips do not establish a sustained lift, a release or autonomous control.

## Real-world experimental setup

[![Side view of the arm beside the basket](images/08-side.jpg)](videos/side.mp4)

[Watch the side view · 2.6 s · silent MP4](videos/side.mp4) · [Full-size still](images/08-side.jpg)

The basket is on the left. On the right, the gripper points down toward the tabletop. The red ball is partly hidden by the fingers, making clearance difficult to judge from this view alone.

| Bench and lighting | Arm and base |
|---|---|
| [![Workspace with overhead light](images/02-workspace.jpg)](images/02-workspace.jpg) | [![Arm folded over the bench mount](images/03-arm.jpg)](images/03-arm.jpg) |
| Red, green and blue balls share the work surface. | The base is clamped at the edge of the bench. |

## Hardware configuration and dual-view observation

| Fixed camera mount | Tabletop layout |
|---|---|
| [![Fixed camera board and mount](images/04-external-camera.jpg)](images/04-external-camera.jpg) | [![Three balls and a perforated white basket](images/05-targets.jpg)](images/05-targets.jpg) |

The fixed camera covers the workspace. The wrist camera moves with the gripper, so the relative pose of the two cameras varies with the arm configuration. The photographs show the mounts and object layout from outside the system.

During the M2-024 camera check, the fixed stream ran at 1920 × 1080 and 29.83 fps, and the wrist stream at 1280 × 720 and 9.07 fps. These are observed rates from one check. The later demonstration pipeline paired images and joint feedback at 5 Hz using host timestamps. The cameras had no shared exposure trigger.

| Reach across the table | Camera board | Cable routing |
|---|---|---|
| [![Oblique view along the arm](images/07-reach.jpg)](images/07-reach.jpg) | [![External view of the wrist camera](images/10-wrist.jpg)](videos/wrist.mp4) | [![Camera cable beside the wrist](images/11-routing.jpg)](images/11-routing.jpg) |

[Watch the wrist assembly from above · 4.6 s · silent MP4](videos/wrist.mp4) · [Full-size still](images/10-wrist.jpg)

The board sits above the gripper. The changing viewpoint in this clip comes from the handheld camera. For the recorded sensor views during phone teleoperation, see [Demo V3](../demos/Demo_V3.mp4).

## End-effector and contact interface

<p align="center">
  <a href="images/06-paper-contact.webp"><img width="33%" src="images/06-paper-contact.webp" alt="Tissue attached to the inner finger surfaces"></a>
  <a href="images/09-fingers.jpg"><img width="62%" src="images/09-fingers.jpg" alt="Red ball between the fingers, seen from above"></a>
</p>

I attached thin tissue to the inner contact surfaces to improve grip. The oblique photograph shows the lining. The overhead view shows how the fingers surround the red ball. Neither view measures normal force, slip or the height of the ball above the table.

## From hardware to simulation

| Physical feature | Representation and uncertainty |
|---|---|
| Base and tabletop | The main Bullet configuration places the shoulder axis 136 mm above the table. This is a simulation candidate pending calibration. The mounting comparison uses 126.059 mm. |
| Red ball | The paired study uses one free rigid sphere with a nominal diameter of 45 mm and an assumed mass of 25 g. The other colors appear in the hardware display. |
| Tissue lining | Local patches model finger contact. Effective friction coefficients of 0.8 and 1.0 are examples from the [simulation sweep](../../experiments/M2-031/figures/05_friction.svg). The paired study uses 1.0 and a nominal thickness of 0.3 mm. Material properties remain unmeasured. |
| Observation and control | An operator controlled the physical demonstrations. In simulation the geometric controller receives object positions, the hybrid switches to that controller, and standalone SmolVLA receives a rendered front image, joint state and language. |

The [physical scoring audit](../../experiments/M2-031/audit.md) explains how contact, unsupported lift, release and placement are assessed from simulation traces. These photographs contribute no additional trials.

[Project documentation](../) · [Project home](../../README.md)
