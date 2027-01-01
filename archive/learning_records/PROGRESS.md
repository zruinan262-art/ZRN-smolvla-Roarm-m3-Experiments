## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

[永久审批策略和受限 Windows 调用](WSL-INTEROP-FIX-003.md)已验证。仅实测互操作。M1 及 ROS2 学习暂停点不变。

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

EXP-003 最低验收通过。Scene A 红圆柱、Scene B 四物体分别完成抓放并返回 Home。Scene C 拒绝并复位，执行中 Stop 后复位，EXP-001/002 切换和指令解析冒烟通过。

[专项报告及证据](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

正常 RViz 专项 A–H 通过。红圆柱三次、蓝球一次、四物体分类和 Scene B 避障均完成。Scene C 拒绝、Stop、Home 复位和旧授权拒绝通过。

[专项报告与证据](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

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

球体 Scene A 的有效截面横向偏差由 19.398 mm 降至 0.318 mm。球体独立闭合角 0.584 rad。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

统一四种 OBJ 身份，RGB 与 Detection 使用同时间戳，复测 EXP-001/002/003，保留原稳定版和优化版。

[本轮报告、证据和暂停点](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

按 2026-12-06 用户决定恢复 Demo 1，独立扩展 EXP-001 视觉抓放、EXP-002 自动分类、EXP-003 避障。Demo V2 实机开发暂缓。原 DEMO-V1-STABILITY-001 及历史实验档案继续保留。本轮为 SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。

[本轮报告与暂停点](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

---

## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。

[现行设计](../../vla_project/demo/DECISIONS.md) · [恢复点](../../vla_project/demo/NEXT_TASK.md)

---

## PHASE-02-RECOVERY-005 · 2026-12-02

001.5-R.10–R.15 离线技术路线评审完成。现行首次 10 mm 无支撑载荷转移仍为 **BLOCKED**；准确暂停点为 **001.5-R.15 等待用户选择并授权**。优先评估 C（独立 J6 Effort），建议项目自有单轴控制器作为实施候选，已安装 Effort GripperActionController 仅可作为将来有安全监督的空载接口对照。B（位置加接触反馈）为备用。仍保留 D01-REV-001、方案 A 平面台、SeededJTC 与原始机械、夹爪和碰撞几何。J1–J5 继续使用已验收位置轨迹基线。

本轮只做离线审查、计算和归档。未切换控制接口，未启动仿真，未执行 Effort/Velocity、V2、GPU、实机、安装、上传、官方源码修改或 Git commit/push。GPU_PAUSED_BY_USER。001.5-R.16–R.19 已制定但未授权、NOT_RUN。未进入 001.2 或 PHASE-03。

[实验与设计](../../vla_project/demo/EXPERIMENTS.md) · [暂停点](../../vla_project/demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-004 · 2026-12-02

保持 D01-REV-001、方案 A 平面台面、SeededJTC、官方原始机械结构与 0.6 rad/s J6 稳态/差分保护。001.5-R 历史分析、坐标系修正、空载对照及微量起抬证据已归档。两条空载轨迹代入原相同的手臂目标、时长与 J6 保持值均通过。空世界移去台面与球体，异常范围收敛至带球接触、桌面约束或直接位置写入的耦合，精确归因未定位。

20 mm 加深组历史预夹持的球侧固定/运动压向力约 0.02594/0.01683 N。坐标及符号统一后，两侧竖直合力 −0.00855 N，桌面 +0.10567 N。此时主要由桌面提供承载。保留 10 g 和原摩擦配置。详见新证据 LOAD_MECHANISM.md。

**BLOCKED：首次 10 mm 无支撑载荷转移。** 继续保持 GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码或结构均未在本轮授权。未进入 001.2 与 PHASE-03。

[实验与结果](../../vla_project/demo/EXPERIMENTS.md) · [恢复点](../../vla_project/demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-003 · 2026-12-02 当前状态

采用 D01-REV-001 方案 A，保护 RECOVERY-002 的 SeededJTC、地面下移 2 mm、定时轨迹和逐物理步速度门控。控制器启动验收结论保留。重新计算的 30、24、20 mm 姿态均在台面通过无接触下探及 ≥1 仿真秒连续双侧接触，其中 30 mm 左右位置均有实测。球体仍由台面支持。

当前 **BLOCKED / 001.4.7 → 001.5 的首次 10 mm 悬空诊断**。首次起抬的 J6 逐物理步差分超限，均确认取消。30 mm 延长起抬至 6.7 仿真秒仍超限。无有效抬升，后续 30/50/100 mm、3 仿真秒保持、自然释放与正式验收尚未执行。没有进入 001.2 或 PHASE-03。

本轮仅本地隔离仿真，保留官方原始夹爪、运动链和碰撞几何。GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码和更换控制路线均不在本轮授权内。

[实验](../../vla_project/demo/EXPERIMENTS.md) · [恢复点](../../vla_project/demo/NEXT_TASK.md) · [SeededJTC](../../vla_project/demo/physics/SEEDED_JTC.md)

## PHASE-02-RECOVERY-002 · 2026-12-02 当前状态

001.4.3-R 启动与低幅轨迹恢复验收通过。项目自有 SeededJTC 在控制器激活时将最新 position state 预填到已借用的 position command，再调用原 JTC。安装的 GazeboSystem、controller_manager 和 JTC 源码及官方 RoArm-M3 结构保持。采用空世界 2 mm 地面修正，在三个独立启动各通过 ≥5 仿真秒稳态，低幅完成和取消回执通过。两种方案 A 完整平面场景均通过独立整机无目标稳态；继续使用 D01-REV-001。现场备用控制路线未启用。

整机稳态和低幅控制的通过范围由证据限定。原 0.4 秒开夹出现原生位置差分超速，两次均确认取消。按物理步差分重新计时后开展接近对照。完整抓取状态见该回合实验档。保持 GPU_PAUSED_BY_USER，未进入 001.2 或 PHASE-03。V2、云端、真实机械臂、安装、上传、Git commit/push、修改官方源码与几何均未授权。

### 物理阶段实际暂停点

001.4.3-R 控制器接管与低幅轨迹通过，001.4.3-R.7 两种方案 A 整机静止通过。后续暂停于 **001.4.7 稳定双侧夹持未通过**。30 mm 左右位置原 0.4 s 开夹均触发速度差分保护并确认取消。按 100 Hz 控制更新与 1 ms 物理步间隔重新计时后，首次 15 mm 预接近在对齐阶段碰球。提高为 35 mm 后，左右两组都完成接近和闭合，J6 约 0.8→0.46 rad、11.686 仿真秒；保持窗口双侧接触均为 0 帧，球分别横移约 11.734 mm 和 11.768 mm，CONTACT_FAIL。24 mm 左位候选完成开夹与高位对齐，下降时固定侧 link5 意外接触球，取消已确认，未闭合。20 mm 候选和摩擦/质量波动试验 NOT_RUN，先解决接近及闭合几何再做下一组。001.5 分段抬升、100 mm、3 秒保持和释放 NOT_RUN。无有效实际抬升，正式验收计数 0。未进入 001.2 或 PHASE-03。

[恢复点](../../vla_project/demo/NEXT_TASK.md) · [故障与实验](../../vla_project/demo/EXPERIMENTS.md)

## PHASE-02-RECOVERY-001 · 当前状态

平面工作台使用 D01-REV-001。双场景静止、桌面接触、外力脉冲后自由滚动及冷启动复位通过无臂诊断，整机动态净空待验。当前 **BLOCKED / 001.4.3-R**。历史和当前空世界均在 J6 控制器加载前出现启动超速。地面下移 2 mm 后，所采样的早期原生超速消失，控制器接管附近仍出现位置跳变。JTC 激活参考参数对照也未通过。所有试次无 Action 目标，未执行夹持、抬升、保持、释放或视觉。

本轮仅本地 V1 仿真与项目自有代码。GPU_PAUSED_BY_USER 持续有效。保持 V2、云端、实机、安装、外传、Git commit/push 与官方源码、夹爪几何修改权限边界。

[修订记录](../../vla_project/demo/DECISIONS.md) · [试验证据](../../vla_project/demo/EXPERIMENTS.md) · [恢复点](../../vla_project/demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-02 · 2026-12-01 当前状态

PHASE-02 已执行并停在 **BLOCKED · 001.4.3 启动位置控制速率**。001.1.1–001.1.4 已生成独立场景、双球和限位台，双场景无臂静止正对照通过。整机静止与动态干涉验收仍待验证。001.4.1–.2 完成原始碰撞网格和球体几何筛查；001.4.3 的全位置控制启动反馈超速，即使移除工作台和球体仍复现。已停止全部运动诊断，未发送 Action 目标。001.4.4–.7 的动态部分与 001.5.2–.7 均 NOT_RUN，001.5.1 仅完成离线受限姿态计算。未冻结验收配置，未进入 001.2 或 PHASE-03。

本轮用户授权 001.1 → 001.4 → 001.5 的本地 V1 仿真和项目自有代码。保持 GPU_PAUSED_BY_USER，V2、云连接、实机、安装、外部上传、Git commit/push 及修改官方源码/夹爪碰撞几何均未获本轮授权。所有新试验为 DIAGNOSTIC_ONLY。历史 PHASE-01 与之前授权记录保留。

[本地诊断与证据](../../vla_project/demo/EXPERIMENTS.md) · [准确恢复点](../../vla_project/demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-01 · 2026-12-01 当前状态

PROJECT-PAUSE-002 对本地 Demo V1 的开发暂停已解除。用户正式授权 V1，本轮授权执行范围为 PHASE-01 的本地只读审计及档案更新。D00–D08 已定稿，PHASE-01 已完成，当前停在 PHASE-02（限位工作台与官方夹爪真实物理抓取开发）开始前。V1 的 001.1–001.9 尚未执行；001.10–001.12 待独立授权。VLA-DEV-011 主线仍暂缓。GPU_PAUSED_BY_USER 继续有效。云控制台当前状态未复核。实机未获授权。

本轮禁止安装、启动仿真或控制、连接云端 GPU、修改官方源码、对外上传及 Git commit/push。历史暂停和授权条款见下文。

[最终决策](../../vla_project/demo/DECISIONS.md) · [实验与复用审计](../../vla_project/demo/EXPERIMENTS.md) · [开发暂停点](../../vla_project/demo/NEXT_TASK.md)

以下保留历史条款与记录。

# 学习进度

## 用途

记录学习阶段、经核实的完成情况和当前暂停点。

## 记录模板

- 学习阶段
- 主题与目标
- 完成情况
- 当前暂停点
- 状态
- 验证依据
- 更新日期

## MIG-001 WSL2 与 Ubuntu 历史档案

来源为用户此前的 ChatGPT 学习记录，时间范围为 2026 年 11 月 28 日及此前。本次 Codex 仅迁移档案，未重新执行历史操作。“已验证（历史）”表示用户提供的历史记录中已有对应结果。

### 系统环境

| 项目 | 历史记录 |
| --- | --- |
| 宿主系统 | Windows |
| WSL | 版本 3.0.5，两个 Ubuntu 发行版均运行于 WSL2 |
| 内存 | 16 GB |
| GPU | NVIDIA GeForce RTX 3050 Ti Laptop GPU，4 GB 显存 |
| F 盘 | 独立的约 1 TB NVMe SSD |
| Ubuntu 22.04 LTS | 已安装，目录 `F:\WSL\Ubuntu-22.04`，用户名 `robotuser` |
| Ubuntu 24.04 LTS | 已安装，目录 `F:\WSL\Ubuntu-24.04`，用户名 `robotuser` |

- **已验证（历史）**：Ubuntu 22.04 安装成功，F 盘的虚拟磁盘有历史检查结果。Ubuntu 24.04 在下载中断后也安装成功。
- 当前 ROS2 学习环境为 Ubuntu 22.04 + ROS2 Humble。Ubuntu 24.04 保留为独立学习环境，ROS2 Jazzy 安装状态为**未验证**。
- **未验证**：历史上执行过设置 Ubuntu 22.04 为默认发行版的操作，最终状态待核实。

## MIG-002 Linux、Git 与 GitHub 历史档案

来源为用户此前的 ChatGPT 历史学习记录及补充知识整理。命令与结果按现有历史资料归档，本次迁移未重新执行历史配置或实验。

用户从 Windows 环境开始零基础学习 Linux。两个独立的 WSL2 Ubuntu 环境见本文件 MIG-001，当前 ROS2 机械臂项目使用 Ubuntu 22.04。

| 环境 | Git 版本 | 可执行文件 | 历史文件大小 | 默认初始化分支 | 用户级身份配置 |
| --- | --- | --- | --- | --- | --- |
| Ubuntu 24.04 LTS | 2.43.0 | `/usr/bin/git` | 约 3.9 MB | `main` | 用户名及邮箱已配置 |
| Ubuntu 22.04 LTS | 2.34.1 | `/usr/bin/git` | 待补充 | `main` | 用户名及邮箱已配置 |

两套 Git 安装和用户级配置相互独立。按隐私要求省略身份配置值。

- Git/GitHub Lesson 1、Lesson 2 的历史状态为**已完成**。
- Git/GitHub Lesson 3 的网页操作部分**待完成**。GH-004 原课程操作的独立验收见 [实验记录](EXPERIMENTS.md)。

## ROS2 与工具环境历史补记

- MIG-003 的安装背景沿用 MIG-001 已登记的 Ubuntu 22.04 LTS + ROS2 Humble；Ubuntu 24.04 LTS 的 Jazzy 状态见原记录。安装证据缺口见 [MIG-003](EXPERIMENTS.md#mig-003)。
- MIG-004 的公开仓库和克隆历史见 [MIG-002 历史课程操作](EXPERIMENTS.md#历史课程操作)。脱敏项目路径为 `~/roarm_ws`，项目分支见 [CP-001](CHECKPOINTS.md#cp-001)。
- MIG-013 当前学习包与正式暂停点见 [下一步学习任务](NEXT_TASK.md)。
- MIG-015 长期目标为学习 Linux、Git 和 GitHub、Python、C++、ROS2、MoveIt2、Gazebo、机械臂运动学与控制、机器视觉、LeRobot 和 VLA，实现完整的机械臂自主抓取项目。

### MIG-014 历史 Codex 状态快照

来源 C 的可恢复字段为 Codex v0.172.0、工作目录 `~/roarm_ws`、Local background server、GPT-6.2-Sol (reasoning low)、provider openai、Workspace (Ask for approval)、AGENTS.md、Default collaboration mode。适用时间限于历史快照，当前环境未复验。

### AI-001.8.2.1 历史学习进度补录

- MIG-003 至 MIG-006 恢复了 Humble 安装与验证、官方仓库和依赖配置、14 包历史编译及 RViz 模型验收。数据库运行时和模型环境变量持久化仍待验证或完成。
- MIG-007 至 MIG-011 恢复了节点、话题、静态和动态 TF、六关节、手动消息发布的历史观测，见 [批次记录](EXPERIMENTS.md#批次记录)。
- MIG-013 历史已学习 package.xml、setup.py、setup.cfg。正式暂停点和待验证命令见 [下一步](NEXT_TASK.md)。

## HUM-028.8.2.4.3 安装验证进度

已验证 `roarm_driver` 的安装前缀和生成的可执行脚本。下一课 HUM-028.8.2.5 待完成。详见 [实验记录](EXPERIMENTS.md#hum-0288243-安装路径和可执行脚本验证)。

## HUM-028.8.2.5.1 读取 RD-005 已验证

`__init__.py` 为 0 字节空文件。下一暂停点为 **HUM-028.8.2.5.2**，等待 ChatGPT 讲解。

## HUM-028.8.2.5.3 软件包发现进度

HUM-028.8.2.5.2 已完成理论学习。RD-005 是空的 `__init__.py`，常规包可以使用它标记包目录。导入常规包时会执行包初始化文件，空文件没有自定义初始化语句。脚本用于执行任务，库供其他代码复用。包发现、包初始化及实际驱动模块执行分别是不同阶段。

本次发现实验已验证，暂停等待 ChatGPT 分析实测结果。HUM-028.8.2.6 待完成。

## HUM-028.8.2.5.4 路径验证进度

已验证 build 包目录为指向源码的符号链接，同时确认了 build 与 install 两个包路径在 Python 搜索路径中的顺序。当前暂停等待 ChatGPT 分析，HUM-028.8.2.6 待完成。

## HUM-028.8.2.6.1 读取 RD-006 的学习进度

HUM-028.8.2.5.4 理论分析已归档。`find_spec()` 报告从 `build/roarm_driver` 发现的路径，`readlink -f` 解析目录符号链接后落到 `src/` 中的 RD-005。`sys.path` 中 build 路径排在该包安装的 site-packages 之前，与 `PYTHONPATH` 中的相对顺序及既有 `--symlink-install` 构建记录一致。具体注入路径的环境钩子仍未追踪。Python 软件包基础课程至此结束。

RD-006 源码已完整读取并建立声明索引。当前暂停在 **HUM-028.8.2.6.2**。

## HUM-028.8.2.7.1 依赖检查进度

HUM-028.8.2.6.2 已完成。归档了 RD-006 结构、声明索引及静态风险。依赖查找已验证，暂停等待理论分析。具体驱动运行未验证。

## HUM-028.8.2.7.3 学习进度

HUM-028.8.2.7.2 已完成，七条 import 的理论已登记。HUM-028.8.2.7.3 六组实验已验证。暂停在 **HUM-028.8.2.7.4**，等待 ChatGPT 分析。

## HUM-028.8.2.7.5 学习进度

HUM-028.8.2.7.4 理论已归档。SDK-001、SDK-005 的完整静态读取及索引已验证。当前暂停在 **HUM-028.8.2.7.6**。

## Fast Track 快速学习模式

合并相关实验并集中更新档案。基础 Linux 命令和 Python 语法融入实际任务。优先分析核心源码、数据流、控制流程及实际功能。沿用既有实验编号、知识点编号、学习档案、Git 安全规则及硬件安全规则。保持验证标准，静态分析和运行验证分别记录，已验证实验复用既有结果。

HUM-028.8.2.7.6 理论已归档。HUM-028.8.2.7.7 静态综合实验已验证。当前暂停在 **HUM-028.8.2.7.8**。

## VLA-001 项目启动

HUM-028.8.2.7.8 已归档。未完成基础课程延期或按需学习，原编号及待完成状态保留。当前暂停在 VLA-002，见[项目总览](../../vla_project/README.md)。

## GH-008.6 与 GH-008.7

GitHub CLI 只读接入已验证，长期规则已登记。实战项目回到 VLA-003 独立 LeRobot 环境搭建。

## GH-008 结项

GitHub CLI 接入验证与安全规则归档完成。继续 Fast Track 项目开发，见 [VLA 项目暂停点](../../vla_project/NEXT_TASK.md)。

## VLA-15D · DAY-01 恢复

MAN-001、002、004、006 中的用户操作已归档。MAN-003 申请已递交、门控 403，MAN-005 下载授权已明确。AUTO 本地综合 40/40；AUTH 云端和实机仍待独立授权；MANUAL 观察门控状态及到货后接线；STUDY 物理盘/虚拟盘、文件哈希与模型严格加载差异。详见 [项目进度](../../vla_project/PROGRESS.md)。

## VLA-L01 · Fast Track 学习归档（2026-11-30）

- VLA-L01-EXP03.1 已验证。用户独立终端读取 `app/__init__.py` 并通过。
- VLA-L01-EXP03.2 已验证。用户独立终端读取 `app/__main__.py`，共 75 行，通过。
- VLA-L01.16、VLA-L01.17.1–17.5 已讲解。
- 理论暂停于 VLA-L01.17.6，`app/__main__.py` 第 28 行 `with ExitStack() as stack:`。知识测试尚未提交成绩。本轮不续课。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

VLA-DEV-004.1 按用户云端操作报告已验证。004.2 已完成停机期间的本地清单、命令核对和离线归档恢复。付费启动与授权传输待确认。VLA-L01.17.6 理论暂停，VLA-DEV-005 实机待执行。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

按用户当轮指示跳过等待控制台数据，复用在线 00000000；6 h/$10/$15 上限未调整，实际账单未核实。FAST-001：A 解包、B 干净固定 worktree、D 校验及恢复、独立 Python 3.10.12 venv、68 B 持久化标记完成。FAST-002：固定依赖安装、pip check、CUDA 实算 14、同步后 BF16 矩阵全部 16、FFmpeg/libsvtav1、π0 导入和离线 Tokenizer 已通过。FAST-003：Windows SCP 实测约 0.368 MB/s，按采样估计尚需约 10.55 h，超过累计 6 h 上限。已停止对应 Windows SCP，保留 82378752 B 部分文件。FAST-004 未执行。FAST-005 环境证据和依赖锁回传、SHA256 校验与恢复通过，已请用户控制台 Stop 并保留磁盘，Inactive 待确认。证据见 outputs/VLA-DEV-004.2/fast-20261130/。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

现有 00000000 环境恢复通过。16 MiB 云端测速退出 0，HTTP 206、3.907 MB/s。固定权重经 SDK 匿名下载 202.44 s，69.18 MB/s，流式 SHA256 与固定哈希一致。真实 strict 一次加载 71.77 s，缺键/额外键均 0，实际共享参数一致。五轮 REAL_MODEL_INFERENCE 输出 float32 [1,50,32]、有限、各 10 次去噪。采样首轮 0.521 s、热轮中位 0.272 s。已回传并本地验证归档。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/。停机已请求，Inactive 待确认，累计账单待核。RoArm 实机和六维验收未执行，VLA-DEV-009 DEFERRED，理论继续暂停。

## DAY-01 收尾 · CLOSE-001–006

DAY-01 实验完成收尾，真实 CUDA 推理与 PERF-001–003 已归档，详见 [项目结果](../../vla_project/RESULTS.md)。

## VLA DAY-02 CONTINUE / DAY-03

已验证五轮真实云端 π0 RAW_SYNTHETIC_ACTION 与异常通信用例。DAY-03 六维、十二维、数据与绑定预检以及三类 MOCK 已完成。真实任务等硬件、校准和数据。最新 GPU 授权记录见 PERMISSIONS.md。


## CLOUD-PAUSE-001 · 用户主动暂停 GPU

DAY-02.04.1–.9 与 DAY-03.01–.08 离线部分已归档。五轮推理、显存、延迟和异常通信证据位于 vla_project/outputs/DAY-02/04-raw-cloud/，DAY-03 证据位于 vla_project/outputs/DAY-03/。两份 SHA256SUMS 共 34 项复核通过。既有日志确认 π0 探针已退出（预期 SIGTERM，143）、SSH 隧道已关闭、证据已回传。GPU 初始 100% 利用率的根因仍未知。

控制台状态为 PENDING_USER_STOP。用户亲自在 Vast 控制台对 00000000 执行 Stop，保留磁盘并确认 Inactive。

VLA 主线暂停于 DAY-03 离线准备之后、首次真实设备识别、标定及采集之前。VLA-DEV-009 为 DEFERRED，VLA-DEV-010 暂停于 010.7 之前，VLA-L01 暂停于 17.6。Gazebo SW-001.6 安装由用户报告成功，SW-001.7 启动与物理仿真待验证。

## GZ-FAST-002–007 · 2026-12-01

002–004 的模型、控制器与六关节物理运动通过。005 的 MoveGroup 规划执行和 RViz 连接通过。006 的 320×240 RGB8、15 仿真帧/秒通过，物理积木未保持夹持。007 工程和证据已归档。

## GZ-FAST-008

接触诊断及本地视觉采集通过。8 个可比较夹持参数条件无一达到抬升门槛。尚未执行搬运、放置和十轮重复。

## GZ-FAST-009

J6 定时位置控制与双侧预夹持通过，抬升保持未通过。被动力矩路线仍封锁。B 线动作、五轮 MOCK、原生 v2.1 双 episode 与回放均通过。

## VLA-DEV-011

路线 C 共用接口、固定 π0 CPU 预处理、真实本地 TCP 与 Gazebo 取消验收完成。真实绑定与硬件分别等待真实数据及设备。

## VLA-DEMO-001 · DEMO-D00

当前优先任务为 VLA-DEMO-001，VLA-DEV-011 暂缓。D00 已完成本地调查及八项讨论准备，暂停在 D01 用户讨论之前。DEMO-001.1–.12 尚未启动。独立规划位于 vla_project/demo/。保留 Gazebo 物理夹持失败和 GPU_PAUSED_BY_USER。V1 须先由用户独立操作并亲自录屏验收，V2 正式开发及云端计算另行授权。

## PROJECT-PAUSE-002 · 2026-12-01

- PROJECT_STATUS = PAUSED_BY_USER
- CURRENT_TASK = VLA-DEMO-001
- LAST_COMPLETED = DEMO-D00
- NEXT_TASK = DEMO-D01_DISCUSSION
- GPU_STATUS = GPU_PAUSED_BY_USER

整个嵌入式机器人及 VLA 项目暂停于 DEMO-D01 仿真场景与机械臂模型讨论之前。DEMO-001.1–001.12 均未启动，DEMO-D01–D08 的推荐方案均待用户批准。既有成果、历史实验编号及暂停记录保留。

恢复须等待用户明确要求继续。先进行 DEMO-D01 技术讨论，用户确认具体方案后再开发。保留先 V1、后 V2 的顺序。两版最终演示均由用户本人操作软件、输入自然语言指令并录屏。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

[验收与复用基线](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md#official-007-close--2026-12-02--%E7%94%A8%E6%88%B7%E7%8B%AC%E7%AB%8B%E9%AA%8C%E6%94%B6) · [OFFICIAL-008 候选计划](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。此前暂停点仍作为历史记录。


## OFFICIAL-008 · 2026-12-02 · 官方 mock 桌面抓放

OFFICIAL-008.1–.6 完成。台面 Z=0.15 m，圆柱初始底面 Z=0.15 m，释放后底面 Z=0.1501001573 m。首次完整执行为 SUCCEEDED / SUCCESS (1)，圆柱仍在绿色台面有效范围内。
OFFICIAL-008.7 的独立验收说明已备，等待用户操作。自动运行停止，GPU_PAUSED_BY_USER。OFFICIAL-007 仍为 PASS / USER_VERIFIED。
[运行及故障证据](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-008/REPORT.md) · [独立验收](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-008/REPRODUCE.md)。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009 · 圆柱体与球体对照计划补充

OFFICIAL-009-A 为圆柱体主线，沿用 OFFICIAL-009.1–.7。新增 OFFICIAL-009-B.1–.7
球体对照候选，先完成 A 再执行 B，建议正式对照每组 5 次独立尝试并纳入失败样本。
OFFICIAL-008 冻结基线和历史 Gazebo 球体物理夹持失败记录保留。
[对照计划与源码核对](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-AB-PLAN/PLAN.md)。

仅归档计划，OFFICIAL-009 = CANDIDATE / NOT_RUN。PAUSED_BY_USER，
GPU_PAUSED_BY_USER。等待明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009-A · 2026-12-02 · 圆柱体安全路径

OFFICIAL-009.1–.6 完成。Mock 首次开发验收及三次独立复验均成功。30 mm 抬升、
放置后沿 world +Z 撤离和任务 Action 均获验证。最小非接触采样净空为 3.547 mm。
离散碰撞检查有分辨率限制，历史 #1 仍为疑似侵入，实际轨迹缺失。
[实验记录](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-A/REPORT.md) · [OFFICIAL-009.7 独立验收](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-A/REPRODUCE.md)。

已停止自动开发，等待用户独立验收。OFFICIAL-009-B.1–.7 保持 NOT_RUN，
GPU_PAUSED_BY_USER。OFFICIAL-008 基线和历史证据继续保留。


## OFFICIAL-009.7-PREP · 基础版用户独立验收

OFFICIAL-009.1–.6 为 COMPLETED，四轮开发验证保留。OFFICIAL-009.7 为
WAITING_USER_VERIFICATION，尚未独立运行。采用单窗口 RViz 基础版，保留
Motion Planning 与 Motion Planning Tasks。双终端命令、记录器、FK 与关停日志见
[用户教程](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/USER-VERIFICATION.md)。新增 [OFFICIAL-009-ERR-XY-001](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/OFFICIAL-009-ERR-XY-001.md)，四轮已报告放置
XY 误差均值 26.7745 mm，尚未解决。GPU_PAUSED_BY_USER，OFFICIAL-009-B.1–.7 NOT_RUN。


## OFFICIAL-009.7-RECOVERY-001 · OFFICIAL-009.7-ERR-001

用户现场确认 .7.1 基础版 RViz 双面板、单 MoveGroup 与三个 active 控制器。
.7.2 因用户终端缺少 rg 提前退出，原 observe.jsonl 已有完整关节反馈，未运行抓取。
冻结入口保留。追加入口使用 GNU grep，并区分匹配、无匹配与工具或文件错误。
[新验收流程](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009.7-RECOVERY-001/USER-VERIFICATION.md)必须使用新证据目录，原用户首次失败记录保留。

OFFICIAL-009.1–.6 COMPLETED，OFFICIAL-009.7 WAITING_USER_VERIFICATION，
OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。等待用户亲自重试。


## OFFICIAL-009-UI-001 · RoArm Task Control

本机 Mock 在同一 RViz 增加五按钮。具有独立管理器、原安全筛选和单 MoveGroup。
已验证真实 GUI 开始与停止，以及三轮服务驱动的抓放与重置。用户最新 OFFICIAL-009.7
原始程序证据通过离线复算，完整抓放视觉确认未明确反馈，历史状态不代签。
[开发与测试报告](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/REPORT.md) · [用户独立验收](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/USER-GUIDE.md)。

恢复点 OFFICIAL-009-UI-001.8，自动运行已停止，等待用户亲自操作。
OFFICIAL-009.1–.6 保持 COMPLETED，OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。


## DAY-CLOSE-20261203 · 收尾与暂停

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。 HUM-029 系列仅登记已讲解理论，未完成实操待验证。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261203/PROGRESS.md)。

## OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

用户反馈原文“我已经操作完了，非常完美。”已归档。最新独立运行 `official009-ui-run-RsD3qV` 核实 Plan Task → Check Safety → Start Task 及一轮成功抓放。第二轮、执行中 Stop Task 与 Reset Scene 缺少本次独立记录。

现行暂停点为 OFFICIAL-009-UI-001.8 · **EVIDENCE_INCOMPLETE / PAUSED_BY_USER**，等待用户下一步指令。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。XY 放置偏差、异常关停、DDS 权限隔离保持 OPEN。本次确认用户 RViz2 会话仍在运行，进程由用户保留。[独立验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-CLOSE/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。[球体开发验收](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

## OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

球体 OFFICIAL-009-B.7 已按 run-JU7cby 登记 COMPLETED / USER_VERIFIED。[球体验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B.7-CLOSE/REPORT.md)。圆柱 UI-001.8 仍为 EVIDENCE_INCOMPLETE。

UI-002.1–.4 完成，在独立域 96 的同一 RViz、管理器和 Mock 中通过 T01–T14 与四轮交替抓放。UI-002.5 已准备统一入口，当前暂停等待用户独立验收。正式 A/B 延期，GPU_PAUSED_BY_USER。保留 XY 偏差、Reset 偶发超时、关停异常与 DDS 权限问题。[统一实验归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/REPORT.md)。

HUM-030.1–.5 为理论初步学习，HUM-030.6–.10 后续。[学习与实现依据](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/HUM-030.md)。

## OFFICIAL-010-FAST-TRACK-001 · 2026-12-04

OFFICIAL-009-UI-002.5 = USER_ACCEPTANCE_SKIPPED_BY_USER，UI-002.1–.4
和 T01–T14 开发证据保留。[用户授权记录](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002.5-SKIP/REPORT.md)。

OFFICIAL-010.1–.7 本机 Mock 开发验证完成。Scene 01/02 双物体共存，T01–T12
通过，四轮指定目标抓放与两个连续顺序均已用运行反馈与 CDR 核实。离线非目标碰撞
负例被拒绝，执行期间选择锁定，Stop 后恢复两物体。当前停在 OFFICIAL-010.7，
等待用户下一步指令。正式 A/B 延期，GPU_PAUSED_BY_USER，未进入 OFFICIAL-011。
[实验记录](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-010/REPORT.md)。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。[收尾总览](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-011-FAST-TRACK-001 · 2026-12-04 · 本机 Mock 已恢复

用户明确要求继续机械臂实验。从 DAY-CLOSE-20261204 的 OFFICIAL-010.7
COMPLETED / DEVELOPMENT_VERIFIED 恢复。历史暂停记录保留，当前仅 OFFICIAL-011
本机 Mock 开发与验证进入进行中。GPU_PAUSED_BY_USER 继续有效。
实验路径为 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/`。

## OFFICIAL-011.7 · 2026-12-04 · 已暂停

OFFICIAL-011.1–.7 COMPLETED / DEVELOPMENT_VERIFIED。独立 ROS 域 98 的本机
Mock 通过双语正例 16、拒绝用例 20、专项控制检查 6 与完整抓放 8 次。
证据为 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/run-8f6gkz/`。
八轮通过各自反馈、动作与轨迹审计。MoveGroup/RViz 关停异常与 XY 等遗留项仍开放。
现行暂停点 OFFICIAL-011.7，PAUSED_BY_USER / GPU_PAUSED_BY_USER，等待用户下一步指令。

## OFFICIAL-012-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-011.7 恢复，前一阶段用户独立界面验收仍未执行。采用独立透视软件渲染
和 OpenCV 二维检测。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
V01–V14 通过，最终证据为
`vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-BIFYRb/`。
178 张评分图像、316 次匹配、零漏检、零误检。首轮证据不齐与关停异常已归档。
本轮无运动、实机、Gazebo 或云端 GPU。现停在 OFFICIAL-012.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER，OFFICIAL-013 未启动。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## OFFICIAL-014-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-013.8 恢复。OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
合成视觉引导本机 Mock 完成十次指定抓放和 S01–S18；第一、第二连续顺序、独立新位置、
量化误差和安全拒绝记录见 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/REPORT.md`。
分批证据、失败和修复记录悉数保留。视觉释放位置使用实际附着变换与具时序的反馈 FK。
最终 ROS 域 101 清空，关停异常及历史用户验收缺项保留。项目暂停于 OFFICIAL-014.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER。DEMO-V1 仅准备计划，未开始最终验收或 π0 推理。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。


## DEMO-V1-STABILITY-001 · 2026-12-04

从 OFFICIAL-014.8 和下午收尾恢复本机合成视觉 Mock。放置根因、变换和
历史逐轮证据已复算。六组配对开发用例平均放置 XY 从 17.147195 mm 降至
0.167193 mm，最大降至 0.231939 mm。S01–S18 通过，附着 Reset 最终单次输入恢复 READY。
正式同会话 T01–T07 通过，T08 在重新感知处以 STALE_VISION 拒绝，无运动。
T09–T20 NOT_RUN。五次冷启动均 READY，MoveGroup 与 RViz 关停异常保留。
停在 DEMO-V1-STABILITY-001.7 BLOCKED / STALE_VISION_BEFORE_MOTION。
GPU_PAUSED_BY_USER，FRICTION-001 和 Gazebo 暂缓，用户验收状态保留。
证据位于 `vla_project/outputs/VLA-DEMO-001/DEMO-V1-STABILITY-001/`。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

新增 REVIEW-001～008 学习索引：ROS2通信、URDF/TF/FK/IK、MoveIt2/MTC、OpenCV、相机与坐标转换、碰撞避障、RViz Qt面板、全链路调用。源码入口详见 `vla_project/outputs/VLA-DEMO-001/CLOSE-001/LEARNING-INDEX.txt`。这些是待学习条目，未登记个人掌握；原 HUM/VIS 编号、暂停点和历史原文保留。
