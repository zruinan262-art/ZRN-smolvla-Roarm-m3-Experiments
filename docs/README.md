# RoArm-M3-S × SmolVLA documentation

Watch the [arm demonstrations](demos/), then follow the [quick start](quickstart/) to check the published results or run the red-ball simulation.

**[Interactive project guide](explorer.html)** · Download the raw HTML file and open it in a browser, or open `docs/explorer.html` in a local checkout. Search 25 experiment folders, compare trajectories from 48 matched runs and browse the directory layout before and after the reorganization.

| [Quick start](quickstart/) | [RoArm Lab](roarm-lab/) | [Experimental results](results/) |
|---|---|---|
| [![Bullet](quickstart/bullet.jpg)](quickstart/) | [![Joint preview](roarm-lab/joint-preview.png)](roarm-lab/) | [![Policy evaluation](evidence/policy.jpg)](results/) |
| Recalculate the tables or run the red-ball example. | Compare camera frames with predicted motion. | Follow the investigation from opening to alignment. |

## Browse by topic

| Guide | Contents |
|---|---|
| [Demonstrations](demos/) | Motion planning, hand guidance and phone teleoperation. |
| [Hardware and setup](hardware/) | Camera placement, gripper pads and six ball positions. |
| [Methods and data](evidence/) | How demonstrations become training examples and evaluation trials. |
| [ROS 2 and MoveIt 2](ros2/) | The upstream guide, with links to the setup for this project. |
| [Research plan](research-plan/) | Next experiments and grasp criteria. |

## Code and records

[Camera tools](../vla_project/m3s/camera/) · [Conversion](../experiments/M2-007/code/convert.py) · [Training](../vla_project/) · [Early inference](../vla_project/smolvla/m2_030/infer30.py) · [Simulation](../examples/) · [ROS 2 source](../src/) · [Experiments](../experiments/) · [History](../archive/)

## Verification and archival notes

The five offline checks use published tables. Run these commands from the repository root with Python 3.9 or later and assertions enabled.

```bash
python3 experiments/LELAB-006/verify.py
python3 experiments/M2-044/plot.py
python3 experiments/LELAB-005/verify.py
python3 experiments/M2-030/verify.py
python3 experiments/M2-035/verify.py
```

All five checks passed on the release copy. The regenerated M2-044 figure matched the published SVG byte for byte. The checks cover the public summaries. They do not rerun training, physics simulation or hardware trials.

<details>
<summary>Historical links and checksums</summary>

The [original snapshot](https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments/tree/f3fe4ccf34bb4b0e9aa0e7fc55120c42b8980cd3) contains 319 Markdown files. Of 2,561 repository references, 503 point to local paths and 70 to other unavailable targets. The reorganization converts 555 unavailable links to labeled text and updates 324 of 328 links affected by the moves. The 22 outstanding references are in preserved output records, including 18 already unavailable and four affected by the moves. The original snapshot retains the previous layout.

Of the 34 entries in the [Demo V1 checksum list](../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/SHA256SUMS), 12 Markdown files are public. Ten match. The [project overview](../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/01_PROJECT_OVERVIEW.md) and [video manifest](../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/07_VIDEO_MANIFEST.md) already differed in the original snapshot. Their contents and recorded checksums are unchanged.

</details>

[Project home](../README.md)
