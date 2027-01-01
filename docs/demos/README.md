# RoArm video archive

Select a thumbnail to watch the video. The table below links to the original MP4 files.

| [V3 · Phone teleoperation](https://youtu.be/Vr7XlM8OX38) | [V2 · Hand guidance](https://youtu.be/gp4uGn0Yrf4) | [V1 · Motion planning](https://youtu.be/B2ZB2kDi4x4) |
|---|---|---|
| [![Fixed and wrist views during phone teleoperation](thumbnails/Demo_V3.png)](https://youtu.be/Vr7XlM8OX38) | [![Recording a demonstration by hand](thumbnails/Demo_V2.png)](https://youtu.be/gp4uGn0Yrf4) | [![Pick-and-place planning in RViz](thumbnails/Demo_V1.png)](https://youtu.be/B2ZB2kDi4x4) |
| I control the physical arm with a phone. The second half shows a geometric controller in simulation. | I guide the arm by hand and record camera frames and six joint angles. | I plan a path with ROS 2 and MoveIt 2 and inspect it in RViz. |

**Demo V4 is in preparation.** The goal is for SmolVLA to control the physical arm throughout the approach, grasp, lift and placement of the ball in the white tray.

## Original recordings

These original H.264 files are 1920 × 1080 at 30 fps. Each thumbnail is a resized frame from its linked recording. The V3 recording combines a real human-operated session and a separate geometry-controlled simulation.

| Video | Bytes | Duration | YouTube |
|---|---:|---:|---|
| [Demo V3](Demo_V3.mp4) | 5,950,906 | 64.834 s | [Dual-camera teleoperation and physics-based grasping](https://youtu.be/Vr7XlM8OX38) |
| [Demo V2](Demo_V2.mp4) | 37,742,495 | 115.600 s | [Real-world data collection](https://youtu.be/gp4uGn0Yrf4) |
| [Demo V1](Demo_V1.mp4) | 17,541,431 | 346.767 s | [Robotic manipulation](https://youtu.be/B2ZB2kDi4x4) |

Run `sha256sum -c SHA256SUMS` from this directory to verify all three originals against the [source manifest](SHA256SUMS).

[Project documentation](../) · [Project home](../../README.md)
