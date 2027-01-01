# ROS 2 source map

Start with the [RoArm-M3-S model](roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro), then follow the [MoveIt 2 planning stages](roarm_main/roarm_moveit_mtc_demo/src/pick_place_task.cpp) from approach to placement. The source tree includes 14 ROS 2 packages across `roarm_main/` and `roarm_else/`.

![Planning in RViz](../docs/evidence/planning.jpg)

| Component | Source |
|---|---|
| [Robot structure](roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro) | Check joint axes and connections between links.<br><code>roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro</code> |
| [Meshes](roarm_main/roarm_description/meshes/roarm_m3/) | Inspect the STL meshes for the links and fingers.<br><code>roarm_main/roarm_description/meshes/roarm_m3/</code> |
| [RViz display](roarm_main/roarm_description/launch/display.launch.py) | Inspect the model publisher, joint sliders and RViz.<br><code>roarm_main/roarm_description/launch/display.launch.py</code> |
| [Planning](roarm_main/roarm_moveit/config/roarm_m3/) | Review kinematics, planning limits and controllers.<br><code>roarm_main/roarm_moveit/config/roarm_m3/</code> |
| [Pick and place](roarm_main/roarm_moveit_mtc_demo/src/pick_place_task.cpp) | Follow the planning stages from approach through placement.<br><code>roarm_main/roarm_moveit_mtc_demo/src/pick_place_task.cpp</code> |
| [Hardware driver](roarm_main/roarm_driver/) | Trace commands and feedback. This link is for source inspection.<br><code>roarm_main/roarm_driver/</code> |
| [Messages](roarm_main/roarm_msgs/) | Check the data exchanged by nodes.<br><code>roarm_main/roarm_msgs/</code> |
| [MoveIt components](roarm_else/) | Read the included MoveIt Servo and MoveIt Task Constructor sources.<br><code>roarm_else/</code> |

Use a ROS 2 environment isolated from hardware drivers for the preview. Planning limits describe the virtual model. Physical operation requires separate calibration and safety checks.

[Project setup](../README.md#reproduce-the-analysis) · [Upstream guide](../docs/ros2/) · [Waveshare workspace](https://github.com/waveshareteam/roarm_ws) · [Simulation examples](../examples/)

[Project documentation](../docs/) · [Project home](../README.md)
