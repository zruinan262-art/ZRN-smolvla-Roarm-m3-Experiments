## DEMO-V1-FINAL-REFINEMENT-001 / OPT-010 · FINAL-UI-LAYOUT · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

保存 RViz 最终默认比例，扩大任务树名称列，完成六行控制按钮与状态区布局。
默认左、中、右实测 420/822/540 px。保留原视觉、规划和安全逻辑。
完成三实验切换和 EXP-001 蓝球抓放冒烟，复核授权、停止、复位与 ROS 图清理。
开发验收 DEVELOPMENT_VERIFIED。精确暂停点为
PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-008–009 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

OPT-008 将 RViz 左栏由 599 px 缩到 300 px，中央场景由 633 px 增到
932 px。右侧保持 550 px，双预览保持 247 × 170。Qt 超宽内容通过滚动
视口访问，分隔条可拖动，重启恢复布局。视觉及安全授权冒烟通过。
本地版本归档范围为当前版源码、脚本、配置和本轮专属档案。
暂停点为 PENDING_USER_ACCEPTANCE，等待最终人工验收及视频录制。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。 DEVELOPMENT_VERIFIED，PENDING_USER_ACCEPTANCE。

新增独立交付目录，包含 DESIGN、USER-GUIDE、ACCEPTANCE、REPORT、ROS overlay、启动和构建脚本、evidence、run-* 与 SHA256 清单。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

新增独立 DEMO-V1-VISUAL-CONSISTENCY-001，含可编译源、启动入口、对照图、日志和 SHA256。

[本轮报告、证据和暂停点](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

扩展目录包含 start.bash、build.bash、control.launch.py、stability001.rviz、vision/、workspace/src/、verify.py、evidence/、run-*/、DESIGN.md、USER-GUIDE.md 与 REPORT.md。

[本轮报告与暂停点](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

---

# Ubuntu 22.04 文件结构 · DAY-02.06

2026-12-01，Ubuntu 22.04.5 LTS / WSL2。只检查已知工程路径。数值是 du -sh 或 du -shx 报告的舍入磁盘占用，父目录包含其子项。

| 路径 | 占用 | 用途及恢复 |
| --- | ---: | --- |
| ~/roarm_ws/src | 11 MiB | ROS2 工作区源码和配置。保留未提交工作、校准及补丁。 |
| ~/roarm_ws/build、install、log | 171、39、3.1 MiB | 构建目录、ROS2 overlay、日志。清理 install 会影响依赖此 overlay 的 shell。 |
| /opt/ros/humble | 319 MiB | ROS2 系统安装。系统包按原环境恢复。 |
| ~/roarm_ws/vla_project | 14 GiB | app 160 KiB，scripts 164 KiB，config 44 KiB，configs 4 KiB，migration 48 KiB。 |
| ~/roarm_ws/learning_records | 228 KiB | 测量时的学习、权限和进度档案，优先备份。 |
| ~/lerobot_waveshare、~/lerobot_v033 | 121、15 MiB | 官方源码 checkout。按固定 commit 重取，先核对本地改动。 |
| ~/vla_tools | 800 MiB | FFmpeg 工具。清理会影响视频工具回退。 |
| vla_project/models/pi0_old_8f50aac | 14 GiB | 公开 π0、配置和校验记录。可按固定哈希重取，清理后离线验收不可用。 |
| vla_project/models/tokenizer_cache | 17 MiB | PaliGemma Tokenizer。获准的 D 归档及哈希支持离线恢复。 |
| vla_project/outputs、datasets | 15 MiB、60 KiB | 实验证据与数据。真实数据、自训练权重及检查点长期保留。 |

Python 实测均为 3.10.12：

- ENV-001 基线使用 /usr/bin/python3。现有档案无独立 ENV-001 venv 路径证据。ROS2 使用系统解释器及 overlay。
- ENV-002 为 ~/vla_envs/waveshare，2.8 GiB，CPU Waveshare 和 RoArm 工具环境。
- ENV-003 为 ~/vla_envs/smolvla，19 MiB，独立 SmolVLA 环境。
- 云端额外 venv 为 /workspace/roarm-vla/environments/pi0-cu126。DAY-02 复验 Python 3.10.12、torch 2.7.1+cu126、torchvision 0.22.1+cu126。

VLA 的 app 包含观测、策略、传输及安全控制。scripts 提供检查、服务与归档。config 保留配置和锁。migration 保留 VLA-DEV-010 分层清单、统一入口、恢复手册及测试。tests、daily_logs、report、figures、videos 分别保存测试、日报、报告与媒体。

小型项目包保留代码、配置、迁移清单和学习档案。实验与依赖证据包另存。真实数据、标定、训练统计与自训练 checkpoint 独立归档并验证恢复。WSL 整盘、系统安装以及公开 π0 权重大文件按恢复成本另行管理。凭据由用户管理。本轮目录检查和日志仅限已知工程路径。

## ARCHIVE-20261205-001 · 机械臂项目文件归档

| 归档文件 | 目标位置 |
| --- | --- |
| 机械臂抓取 初步仿真模拟.mp4 | `F:\Robot_Videos\Demo_V1\机械臂抓取 初步仿真模拟.mp4` |

两个副本均已通过大小和 SHA256 校验。详见 [2026-12-05 归档记录](../../vla_project/daily_logs/2026-12-05.md#archive-20261205-001--%E6%9C%BA%E6%A2%B0%E8%87%82%E9%A1%B9%E7%9B%AE%E6%96%87%E4%BB%B6%E5%BD%92%E6%A1%A3)。
