# Project history

The [ROS 2 learning notes](learning_records/INDEX.md) and [early demos](../docs/demos/) trace the project from motion planning to recording demonstrations on the physical arm. For current instructions and results, see the [quick start](../docs/quickstart/) and the [experiment archive](../experiments/).

| Period | What to read | Records |
|---|---|---|
| ROS 2 exercises | Workspace setup, visualization and troubleshooting. | [Index](learning_records/INDEX.md) · [Errors](learning_records/ERRORS.md) |
| Early planning demo | The frozen build used synthetic images and simulated motion. Open the original revision for the historical links. | [Original snapshot](https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments/tree/f3fe4ccf34bb4b0e9aa0e7fc55120c42b8980cd3/vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/) · [Videos](../docs/demos/) |
| December 2026 handover | The development environment and its status at that time. | [Handover](RESUME.md) · [WSL notes](learning_records/WSL-INTEROP-FIX-003.md) |
| Single-arm research | Camera tools, conversion, training and evaluation. | [Daily logs](../vla_project/daily_logs/) · [Model code](../vla_project/) |

Historical plans, permissions, device paths and cloud settings apply only to the recorded sessions. Local and omitted artifacts are unavailable in this repository. The early dual-arm plan predates the single-arm red-ball experiments.

## Where the files moved

| Original location | Current location |
|---|---|
| `learning_records/` | [Thirteen learning notes](learning_records/) |
| `RESUME.md` | [December handover](RESUME.md) |
| `ROS2_ROARM.md` and `images/` | [ROS 2 guide](../docs/ros2/) and its [seven images](../docs/ros2/images/) |

The [early archiving script](../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261202/archive.py) and the [backup script](../vla_project/scripts/project_backup.sh) expect the previous local directory layout. The backup script also references files omitted from the public repository. The frozen records retain their original paths. Follow the [original snapshot](https://github.com/zruinan262-art/ZRN-smolvla-Roarm-m3-Experiments/tree/f3fe4ccf34bb4b0e9aa0e7fc55120c42b8980cd3) to resolve links as they were recorded.

The Demo V1 checksum list covers 34 files. This public snapshot contains 12 of them. Ten match the list. The project overview and video manifest already differed before this reorganization. See the [verification notes](../docs/README.md#verification-and-archival-notes).

[Historical commands](learning_records/COMMANDS.md) · [Early experiments](learning_records/EXPERIMENTS.md) · [Current research plan](../docs/research-plan/)

[Project documentation](../docs/) · [Project home](../README.md)
