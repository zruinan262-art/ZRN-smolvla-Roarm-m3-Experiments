## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

[专项记录](WSL-INTEROP-FIX-003.md)含目的、命令、文件、问题和实际结果。安装版 128 项策略核验、55 次参数拒绝，两个全新进程 4 次 Windows 互操作成功。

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

EXP-001 四目标、EXP-002 四件分类及 Stop/Reset、EXP-003 A/B/C 和 Scene B 蓝球均完成开发验收。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

七场景视觉对照和运动回归使用本机 Mock，结果和历史失败见独立报告。

[本轮报告、证据和暂停点](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

视觉、队列、障碍与控制的最低功能矩阵、实际坐标、规划与 FCL 量测、失败和关停异常，见本轮独立报告和原始证据。既有 ACC、OFFICIAL 和稳定版历史编号保留。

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

# 实验记录

## 用途

记录实验从目标、操作到验证的全过程。

## 记录模板

- 实验编号
- 实验日期
- 实验目的
- 步骤与命令（含作用、参数和预期结果）
- 涉及文件
- 实际输出
- 实验结论
- 验证状态
- 遇到的问题
- 下一步任务

## MIG-001 WSL2 与 Ubuntu 历史档案

来源为用户此前的 ChatGPT 学习记录，时间范围为 2026 年 11 月 28 日及此前。本次 Codex 仅迁移档案，未重新执行历史操作。“已验证（历史）”表示用户提供的历史记录中已有对应结果。

各实验的具体日期和原始终端输出仅在资料提供对应信息时记录。历史命令的含义和预期结果见 [命令记录](COMMANDS.md)。

| 原始实验编号 | 目的 | 步骤或命令 | 涉及文件及实际结果 | 验证状态 |
| --- | --- | --- | --- | --- |
| HUM-001 | 检查 WSL2 环境 | 检查 WSL 与发行版环境，原命令归属待补充 | 历史环境记录 WSL 3.0.5，两个 Ubuntu 发行版均使用 WSL2。原始输出待补充 | 未验证（该实验的原始输出） |
| HUM-002 | 查询可在线安装的 Linux 发行版 | 原命令待补充 | 发行版查询输出待补充 | 未验证 |
| HUM-003 | 将 Ubuntu 22.04 安装到 F 盘 | `wsl --install -d Ubuntu-22.04 --location F:\WSL\Ubuntu-22.04 --web-download` | 在指定目录安装成功，原始终端输出待补充 | 已验证（历史） |
| HUM-003.1 | 核实 Ubuntu 22.04 的 F 盘安装位置 | `dir F:\WSL\Ubuntu-22.04` | 找到 `ext4.vhdx`，当时大小为 1,455,423,488 字节，约 1.36 GiB | 已验证（历史） |
| HUM-004 | 创建 Ubuntu 22.04 用户 | 创建用户，原操作输出待补充 | 历史记录显示用户名为 `robotuser` | 已验证（历史用户创建结果） |
| HUM-004.1 | 验证系统与用户主目录 | 原命令待补充 | 系统和主目录检查的原始输出待补充 | 未验证 |
| HUM-004.2 | 设置 Ubuntu 22.04 为默认发行版 | `wsl -s Ubuntu-22.04` | 历史操作已进行，最终默认发行版待核实 | 未验证 |

下一步可在 Windows PowerShell 通过上方命令记录中的发行版列表命令核实当前默认项。

## AI-001.8.2 / MIG-001 迁移执行记录

- 实验日期为 2026 年 11 月 29 日。目的是归档用户提供的 WSL2 与 Ubuntu 历史学习记录。
- AI-001.8.2-01 使用 `cat` 读取项目规则和五份档案，并使用 `git --no-optional-locks status --short --branch` 获取分支和简洁状态。实测五份档案原有内容为框架模板。
- AI-001.8.2-02 更新 `PROGRESS.md`、`COMMANDS.md`、`KNOWLEDGE.md`、`EXPERIMENTS.md` 和 `ERRORS.md`，将本批历史资料按用途追加到既有模板之后。
- AI-001.8.2-03 使用 `python3 -` 从标准输入运行核对脚本，检查模板、迁移章节、原始编号、条目数量及待核实状态。五份档案各有一个迁移章节，核对到 7 个原始实验编号、6 条命令、10 个知识点和 1 条错误记录。再次查询 Git 状态，分支仍领先本地记录的远端跟踪分支 1 个提交，`learning_records/` 仍为未跟踪。
- 迁移验证状态为**已验证**。历史默认发行版状态、网络错误根因及缺失的原始编号仍待补充。下一步为核对 Windows 上的默认发行版标记。

## MIG-002 Linux、Git 与 GitHub 历史档案

来源为用户此前的 ChatGPT 历史学习记录及补充知识整理。命令与结果按现有历史资料归档，本次迁移未重新执行历史配置或实验。

### 历史课程操作

- **GH-004**：搜索 RoArm-M3-S 相关 GitHub 仓库。原课程独立验收记录**未验证**，具体操作日期和原始输出待补充。
- 后续历史记录显示已成功克隆 Waveshare 官方仓库 [roarm_ws](https://github.com/waveshareteam/roarm_ws.git)，分支为 `ros2-humble`，项目路径为 `/home/robotuser/roarm_ws`。克隆及工作空间验证过程留待 MIG-004，Git 恢复检查点与回滚实验留待 MIG-012。

### AI-001.8.2 / MIG-002 迁移执行记录

- 实验日期为 2026 年 11 月 29 日。目的是归档 Linux、Git 和 GitHub 历史学习资料。
- MIG-002-01 使用 `rg -n` 检查档案标题及编号并显示行号，使用 `cat` 读取项目规则和五份原档案。使用 `git --no-optional-locks status --short --branch` 跳过可选锁定并读取简洁分支状态。原档案已有模板，适用文件已有 MIG-001，目标编号尚未写入。
- MIG-002-02 使用 `python3 -` 从标准输入运行追加脚本，预期只更新指定五个档案。脚本实际输出五个目标文件路径。
- MIG-002-03 对照写入前的内容及迁移资料，检查模板、MIG-001、原始编号、条目和隐私字段。预期确认 MIG-002 各写入一次、历史内容保留，Git 状态与写入前一致。
- 验证状态为**已验证**。GitHub 原课程独立验收及缺失的原始编号待补充。克隆与工作空间验证留待 MIG-004，恢复检查点与回滚实验留待 MIG-012。

## MIG-002 本地内容审计

现有五份档案有 MIG-002 记录。已核对 [命令表](COMMANDS.md#已找回原始编号的命令)的三条原编号映射以及上方 GH-004 原条目。GH-004 的原课程独立验收、GIT-001 至 GIT-007 完整映射待补充。MIG-002 新增段落中的 Git 身份仅见配置状态。既有档案中相关段落仍含旧版个人绝对路径，另有 MIG-001 的具体用户名。按保留旧记录要求原样保留。状态为**部分审计**，原因是旧档脱敏与原课程验收仍有缺口。

## 批次记录

来源标记参见 [总索引](INDEX.md#历史迁移索引)。以下为 AI-001.8.2.1 根据用户恢复的 ChatGPT 历史记录补录。已验证指历史证据支持的结果；本次操作只验证档案写入。原实验日期和编号缺失时待补充。

### MIG-003

**ROS2 Humble 安装**。

历史已验证环境为 Windows + WSL2、Ubuntu 22.04 LTS（`lsb_release -cs` → `jammy`）、ROS2 Humble（`echo $ROS_DISTRO` → `humble`）。Python 3.10.12（`/usr/bin/python3`）、Git 2.34.1、rosdep 0.27.0、pip 22.0.2。历史记录确认 `sudo apt update`、`sudo apt upgrade` 成功，生成并验证 en_US.UTF-8，启用 universe，安装 curl、ROS2 apt source 包 1.3.0~jammy、ros-humble-desktop、colcon、rosdep 与 MoveIt2；检查过 MoveIt2 包列表，`ros2 --help` 成功且 RViz 启动成功。具体日期、完整命令与编号、软件源及密钥配置、环境加载及原始安装和示例日志仍待补充。

### MIG-004

**RoArm 仓库及依赖**。

历史克隆记录为 1844 objects、30.41 MiB，成功，初始工作区 clean；`src` 含 `roarm_else`、`roarm_main`。历史检查为 `pwd`、`git status`、`ls -la`、`git branch`、`git remote -v`、`ls src`、`colcon list`。公开地址与分支见 MIG-002，命令见 [命令记录](COMMANDS.md)。

`build_first.sh` 原路径为 `/home/ws/roarm_ws`，先备份，再以 sed 将路径换成本地工作空间绝对路径（脱敏表示 `~/roarm_ws`），`git diff` 验证两处替换。requirements.txt 包含 pyserial、requests、json（Python <3.10 条件项）、simplejson（≥3.10）、pytest、flake8、roarm-sdk==0.1.0。用户级安装成功，simplejson 4.3.0、roarm-sdk 0.1.0。pip 检查及仓库依赖问题见 [错误记录](ERRORS.md)。

rosdep init/update 成功，用户选择 SQLite。备份 `src/roarm_main/roarm_moveit/package.xml` 为同目录的 `package.xml.bak`，将 warehouse_ros_mongo 改为 warehouse_ros_sqlite。依赖检查输出 `All system dependencies have been satisfied`，确认安装 moveit_ros_warehouse、warehouse_ros、warehouse_ros_sqlite，插件类为 `warehouse_ros_sqlite::DatabaseConnection`。历史检查发现 `roarm_moveit.launch.py` 仍含 MongoDB 参数和代码，`db_node`、`reset_node` 的 `ld.add_action` 调用被注释。数据库运行时未验证。克隆时提交、sed 原文、完整日志与相关原编号仍待补充。

### MIG-005

**14 个软件包编译**。

HUM-023 系列。**HUM-023.1** 历史资源检查为总内存约 7.6 GiB、可用约 7.0 GiB、Swap 2 GiB、`nproc` 为 16、Linux 虚拟文件系统约 1007 GiB、已用约 5.0 GiB。虚拟文件系统与 F 盘实际余量分别计量。

| 实验编号 | 包 | 耗时（秒） |
| --- | --- | ---: |
| HUM-023.2 | roarm_msgs | 21.9 |
| HUM-023.4 | moveit_servo | 112 |
| HUM-023.5 | rviz_marker_tools | 35 |
| HUM-023.6 | moveit_task_constructor_msgs | 20 |
| HUM-023.7.2 | moveit_task_constructor_core | 399 |
| HUM-023.8 | moveit_task_constructor_capabilities | 62 |
| HUM-023.9 | moveit_task_constructor_visualization | 267 |
| HUM-023.10 | roarm_moveit_cmd | 85 |
| HUM-023.11 | roarm_moveit_ikfast_plugins | 93 |
| HUM-023.12 | roarm_moveit_mtc_demo | 89 |
| HUM-023.13 | roarm_moveit_servo | 56.1 |
| HUM-023.14 | roarm_description | 6.31 |
| HUM-023.15 | roarm_driver | 1.61 |
| HUM-023.16 | roarm_moveit | 5.17 |

14/14 历史编译和 `ros2 pkg prefix` 验证成功。roarm_driver 为 ament_python，其余 13 包为 ament_cmake。最后三包合并构建约 13.4 秒，命令见 [命令记录](COMMANDS.md)。**HUM-023.3** 验证 `~/roarm_ws/install/roarm_msgs`；ServoStatus 为 msg，ServoCommandType、MoveLineCmd、MoveJointCmd、MoveCircleCmd、GetPoseCmd 为 srv。失败与警告见 [错误记录](ERRORS.md)。逐包原始命令、完整日志和退出状态待补充。

### MIG-006

**RViz 模型显示**。

历史已验证。HUM-027 系列检查模型选择。**HUM-027.4** 设置 `ROARM_MODEL=roarm_m3`，**HUM-027.5** 以 echo、printenv 验证；永久写入 bashrc 待完成。

**HUM-028.1** 阅读 `src/roarm_main/roarm_description/launch/display.launch.py`：11–19 行为包路径、环境变量、Xacro 路径；21–22 行为 Xacro 转 XML；24 行为 RViz 配置；26–31 行为 gui 参数；33–40、42–47、49–54、56–62 行依次为 robot_state_publisher、joint_state_publisher、joint_state_publisher_gui、RViz；64–70 行为 LaunchDescription。用途为模型显示，无实机驱动节点。

**HUM-028.2** 通过 `--show-args` 确认 gui 默认 True。**HUM-028.3** 启动后 RViz 与 GUI 运行，Global Status OK、Fixed Frame world、RobotModel OK、约 31 FPS。**HUM-028.4.1** 取消 RobotModel 的 Inertia 显示；**HUM-028.4.2** Views Distance 调为 1.5。启动流程见 [命令记录](COMMANDS.md)，范围为 RViz 运动学模型。截图和 RViz 配置原件待补充。

### MIG-007

**Node 节点**。

HUM-028.5 系列历史观察。**HUM-028.5.3** 节点列表及详情如下。N4 仅保存名称前缀。

| 详情编号 | 节点 | 订阅 | 发布 |
| --- | --- | --- | --- |
| HUM-028.5.4.1 | N1 `/joint_state_publisher_gui` | /robot_description | /joint_states、/parameter_events、/rosout |
| HUM-028.5.4.2 | N2 `/robot_state_publisher` | /joint_states、/parameter_events | /robot_description、/parameter_events、/rosout、/tf、/tf_static |
| HUM-028.5.4.3 | N3 `/rviz2` | /parameter_events、/robot_description | /clicked_point、/goal_pose、/initialpose、/parameter_events、/rosout |
| HUM-028.5.4.4 | N4 `/transform_listener_impl_` | /tf、/tf_static、/parameter_events | /rosout |

N4 与 RViz 的归属是历史推断。**HUM-028.5.5** 验证 rqt_graph 安装和启动。**HUM-028.5.5.4.1** 用 Nodes/Topics(active) 查看 N1 → /joint_states → N2 → /tf、/tf_static → Transform Listener，N2 还发布 /robot_description。图中另见 N5 rqt_gui_py_node 和 N6 ROS2 daemon 相关节点。ROS2 daemon 用于发现相关的 CLI 工作，话题消息由端点通信。原始完整输出、截图及具体启动退出记录待补充。

### MIG-008

**Topic 话题**。

HUM-028.6 系列。**HUM-028.6.2** 与 **HUM-028.6.3** 历史确认以下九个话题及类型。

| 话题 | 类型 |
| --- | --- |
| /clicked_point | geometry_msgs/msg/PointStamped |
| /goal_pose | geometry_msgs/msg/PoseStamped |
| /initialpose | geometry_msgs/msg/PoseWithCovarianceStamped |
| /joint_states | sensor_msgs/msg/JointState |
| /parameter_events | rcl_interfaces/msg/ParameterEvent |
| /robot_description | std_msgs/msg/String |
| /rosout | rcl_interfaces/msg/Log |
| /tf | tf2_msgs/msg/TFMessage |
| /tf_static | tf2_msgs/msg/TFMessage |

**HUM-028.6.4** /joint_states 有 1 个发布者（joint_state_publisher_gui，Reliable、Volatile）和 1 个订阅者（robot_state_publisher，Best Effort、Volatile），兼容且通信成功。**HUM-028.6.5** JointState 包含 header、name（string[]）、position、velocity、effort（float64[]）。数值数组与 name 等长或为空；空值表示相应量未提供。

**HUM-028.7.2** 历史频率 9.995～10.000 Hz，最终 9.999 Hz，间隔最小 0.099 秒、最大 0.102 秒，标准差 0.00059 秒，window 159。**HUM-028.7.3** 带宽 2.20～2.24 KB/s，约 0.22 KB/条，窗口 90 条。原始完整输出与采样日期待补充；关节样本见 MIG-010。

### MIG-009

**TF 与运动学**。

**HUM-028.6.6** 静态 TF 两端为 Reliable + Transient Local。**HUM-028.6.6.2.1** 成功读取静态数据，首次等待见 [错误记录](ERRORS.md)。原始 TF 与坐标系编号见 [TF 历史数据](KNOWLEDGE.md#tf-历史数据)。

**HUM-028.7.4.7** 历史记录六条基准动态变换。J1 约 0.493 rad 时，`base_link → link1` 平移 (0, 0, 0) m、四元数 (0, 0, 0.244, 0.970)、RPY (0, -0, 0.493) rad 与 (0, -0, 28.224) deg，验证 GUI、joint_states、TF 和 RViz 一致。旋转矩阵如下。

```text
0.881  -0.473  0
0.473   0.881  0
0       0      1
```

TCP 正运动学历史验证（base_link → hand_tcp）：基准平移 (0.045, -0, 0.602) m，四元数 (-0, -0.707, -0, 0.707)，RPY (-3.127, -1.571, 3.127) rad，接近万向节锁。J2 约 0.501 rad 时，平移 (0.304, -0, 0.513) m，四元数 (-0, -0.510, 0, 0.860)，RPY (-0, -1.070, 0) rad。该角度属于 TCP 实验，与 MIG-010 的 J2 采样分别保留。齐次矩阵如下。

```text
0.480  0  -0.877  0.304
0      1   0     -0
0.877 -0   0.480  0.513
0      0   0      1
```

**TF-013** 历史 TF Tree 为 9 帧、8 条关系（6 动态、2 静态），动态采样约 10.197 Hz，Buffer 约 5.001 秒。**TF-FILE-001** 为 `~/frames_2026-11-29_19.49.14.pdf`，约 16 KB，历史已用 Windows 文件管理器打开并检查。J6 单独运动理论上不改变 link5 → hand_tcp 静态变换，独立实验及逆运动学原计算待补充。

### MIG-010

**六个关节运动实验**。

**HUM-028.7.1.1 / JS-001** 单次读取 /joint_states。时间戳 sec 1795857248、nanosec 958285961，frame_id 为空，velocity、effort 为空数组。name 顺序见下表。基准 position 为 `[0, 0, -0.0002550000000000052, 0, 0, 0]` rad，J3 偏差原因未验证。

**HUM-028.7.1.2.1 / JS-002** 持续读取，sec 1795947551、nanosec 976832823，position 与 JS-001 一致。**HUM-028.7.1.2 / JS-003** 的 J1 时间戳及实测值见下表，GUI 约 0.493 rad，余项保持基准，RViz 和终端同步通过历史验证。

**HUM-028.7.4** 通过 GUI 逐一改变关节，实验间用 Center 恢复基准。记录的基准时间戳 sec 1795948056、nanosec 977157271。J1 沿用较早的 JS-003，时间早于该基准快照。

| 关节 | name | 实测 position（rad） | sec | nanosec |
| --- | --- | ---: | ---: | ---: |
| J1 | base_link_to_link1 | 0.4926028800000002 | 1795947718 | 877429819 |
| J2 | link1_to_link2 | 0.48412056000000026 | 1795948124 | 576940623 |
| J3 | link2_to_link3 | 0.47335000000000016 | 1795948208 | 177461736 |
| J4 | link3_to_link4 | 0.48412056000000026 | 1795948287 | 176778135 |
| J5 | link4_to_link5 | 0.45867359999999957 | 1795948359 | 777142644 |
| J6 | link5_to_gripper_link | 0.48644999999999994 | 1795948437 | 477606797 |

历史已验证六项 GUI、RViz 和终端 position 变化，测量对象为模型状态。除已报告的 J1 GUI 读数外，独立目标值和完整采样日志待补充。

### MIG-011

**手动消息发布**。

HUM-028.7.5 系列，使用独立模型测试话题 /learning_topic，类型 std_msgs/msg/String、字段 string data。**MSG-001** 单次发送 Hello ROS2，成功收到 1 条并正常退出。**HUM-028.7.5.3 / MSG-002** 以配置 1 Hz 发送 Learning ROS2，收到 5 条，1 Hz 未独立测量。**HUM-028.7.5.4** 配置 2 Hz 持续发布 Continuous ROS2。**HUM-028.7.5.5 / MSG-003** 测得 1.999～2.000 Hz，最终 2.000 Hz，最小间隔 0.499 秒、最大 0.501 秒、标准差 0.00039 秒，window 24。**HUM-028.7.5.6** rqt_graph 验证 N7 `/_ros2cli_2039` → /learning_topic → N8 `/_ros2cli_2128`（当次动态节点名）。**HUM-028.7.5.7** 停止两端后恢复原有九个话题，/learning_topic 消失。完整持续发布命令、QoS、原日志及实体连接证据待补充。

### MIG-012

**Git 检查点与恢复**。

补录的 CP-001.1、CP-001.2、CP-001.3 及 GF 原编号集中见 [检查点](CHECKPOINTS.md#cp-001)。历史 tag 核验和独立回滚成功。当前引用与完整哈希未复查，WSL 完整备份尚未执行。

### MIG-013

**Python 官方源码学习**。

恢复资料明确原标题指 Waveshare 官方 RoArm 项目中使用 Python 编写的源码。**HUM-028.8.1** 历史验证 Python 3.10.12、`/usr/bin/python3` 与 `/opt/ros/humble/local/lib/python3.10/dist-packages/rclpy/__init__.py` 可用。

**HUM-028.8.2.1** 包根目录 `src/roarm_main/roarm_driver`，相对路径及原编号如下。

| 编号 | 文件 | 历史大小 |
| --- | --- | --- |
| RD-001 | package.xml | 639 B |
| RD-002 | setup.py | 708 B |
| RD-003 | setup.cfg | 93 B |
| RD-004 | resource/ | 目录 |
| RD-005 | roarm_driver/__init__.py | 待补充 |
| RD-006 | roarm_driver/roarm_driver.py | 待补充 |
| RD-007 | test/test_copyright.py | 待补充 |
| RD-008 | test/test_flake8.py | 待补充 |
| RD-009 | test/test_pep257.py | 待补充 |

**HUM-028.8.2.2** 阅读 package.xml：XML 1.0、format 3、roarm_driver、0.0.0、描述和 license 有 TODO；test_depend 为 ament_copyright、ament_flake8、ament_pep257、python3-pytest，build_type 为 ament_python。运行依赖仍待对照 import。

**HUM-028.8.2.3** 阅读 setup.py：`from setuptools import find_packages, setup`、`package_name = 'roarm_driver'`、`version='0.0.0'`、`packages=find_packages(exclude=['test'])`；data_files 安装 ament index 标记和 package.xml；`install_requires=['setuptools']`、`zip_safe=True`、`tests_require=['pytest']`。入口为 `roarm_driver = roarm_driver.roarm_driver:main`。**HUM-028.8.2.3.3.1** 在包根目录发现 `['roarm_driver']`，**HUM-028.8.2.3.3.2** 可执行项发现输出 `roarm_driver roarm_driver`，真实驱动未运行。

**HUM-028.8.2.4.1** setup.cfg 内容：

```ini
[develop]
script_dir=$base/lib/roarm_driver
[install]
install_scripts=$base/lib/roarm_driver
```

**HUM-028.8.2.4.2** 已讲解 develop/install mode、symlink-install、Installation Prefix、Symbolic Link 及三个配置文件的关系。正式续接见 [下一步](NEXT_TASK.md)，驱动实现和测试仍待学习。

### MIG-014

**Codex 环境配置**。

**AI-001.1** 初始找不到 codex。**AI-001.2** Node.js、npm、nvm 未安装或未找到。**AI-001.3.1** 下载 nvm v0.41.0 官方脚本 `https://raw.githubusercontent.com/nvm-sh/nvm/v0.41.0/install.sh` 到 `/tmp/nvm-install.sh`，约 20 KB，只检查开头 20 行；完整安全审查未做。安装前备份 `~/.bashrc.before-nvm-20261129`，安装后差异确认原内容保留并追加初始化，版本核验成功。**AI-001.3.2** nvm 安装 Node.js v24.22.3、npm 11.19.1，校验通过。**AI-001.3.3** 核验 Node.js 版本、路径、nvm current；**AI-001.3.4** 核验 npm 版本、路径、全局前缀。**AI-001.4** 安装 Codex added 2 packages、约 26 秒、codex-cli 0.172.0，已核验可执行路径及 npm 全局包列表。**AI-001.5** 初次 `codex login status` 为 Not logged in，后续登录完成。**AI-001.6.1** 命令及批准模式见 权限记录 *(not in this snapshot)*。**AI-001.6.2** 历史工作空间检查确认 ros2-humble、HEAD b792457、CP-001、14 包、roarm_driver 为 ament_python、入口 roarm_driver.roarm_driver:main；无官方源码变更。Bubblewrap 细节见 [错误记录](ERRORS.md)。原始完整安装和核验输出仍待补充。

### MIG-015

**AI 规则及档案建设**。

**AI-001.7.1** 创建 10 章 AGENTS.md，历史大小 3573 B，官方源码无变更。**AI-001.7.2** 发现单次任务限制被写入长期规则。**AI-001.7.2.1** 第 10 章修订为每次任务执行规范，文件 4025 B，第 1 至 9 章逐字节一致，历史编号及暂停点保留。**AI-001.7.3** 历史 `/status` 显示 `Agents.md: AGENTS.md`，规则已进入会话上下文，内部机制仍未验证，见 权限记录 *(not in this snapshot)*。AI-001.8.1 的历史验收及 AI-001.8.2 的批次衔接见相邻章节及 [索引](INDEX.md)。完整历史脚本仍待补充。

### AI-001.8.1 档案框架历史验收

来源 C，2026-11-29，**历史报告已验证**。目录为 `~/roarm_ws/learning_records/`。创建时 9/9 个文件和必需章节、8/8 个相对链接通过。每份有中文标题、用途及模板，创建时模板为空白，采用 UTF-8 和独占创建模式 `x`。历史命令编号见 [命令记录](COMMANDS.md#mig-015-档案框架历史命令)。

| 档案 | 创建时大小 |
| --- | ---: |
| INDEX.md | 492 B |
| PROGRESS.md | 217 B |
| COMMANDS.md | 243 B |
| KNOWLEDGE.md | 245 B |
| EXPERIMENTS.md | 298 B |
| ERRORS.md | 253 B |
| CHECKPOINTS.md | 295 B |
| PERMISSIONS.md | 303 B |
| NEXT_TASK.md | 238 B |

以上大小为创建快照。历史报告记载当时仅创建档案框架，AGENTS.md 与官方源码保持原状，软件安装及 Git commit/push 均未执行。

### AI-001.8.2 / MIG-003 至 MIG-015 导入验收

- 日期为 2026-11-29。目的是分类导入粘贴的历史迁移包，并审计 MIG-002。根目录未找到独立源文件，以用户提供的全文为依据。
- MIG-003–015-01 使用 `ls -l --` 查看指定路径，`cat` 读取 AGENTS.md 和 9 份原档案，`git --no-optional-locks status --short --branch` 读取简洁分支状态。预期识别档案、规则和旧记录，实际确认 9 份档案均存在。
- MIG-003–015-02 使用 `python3 -` 从标准输入运行追加脚本，先按内容和标题判重。实际输出 9 个目标均已追加。
- MIG-003–015-03 读回比对 AGENTS.md 和 9 个文件的原始前缀、追加内容、批次入口、链接、历史大小与隐私模式，并复查 Git 状态。9 份原档及模板保留，13 个批次均有历史证据说明和缺口，8 个原索引目标与新增相对链接可解析。新增内容未发现个人身份字段。既有 PROGRESS.md 和 EXPERIMENTS.md 仍有历史隐私字段，详见 MIG-002 审计，未删除原记录。
- 验证状态为**导入已验收，原始资料部分缺失**。MIG-001 保留历史验收，MIG-002 为部分审计。导入前后 Git 状态一致，档案目录仍为未跟踪。下一步见 [正式课程续接](NEXT_TASK.md#mig-013-正式课程续接)。

### AI-001.8.2.1 历史实验数据补录与修正

- 日期为 2026-11-29。目的是按用户恢复的历史资料补录 MIG-003 至 MIG-015，保留原编号和仍缺少的证据。
- AI-001.8.2.1-01 使用 `cat` 读取项目规则和九份档案，使用 `git --no-optional-locks status --short --branch` 获取简洁状态，用作前后对照。
- AI-001.8.2.1-02 使用 `python3 -` 从标准输入运行补录脚本。首次在写入前因替换文本中的 Windows 路径反斜杠被正则当作转义而退出；改用函数返回替换文本后，读回九份文件均与拟写入内容一致。
- AI-001.8.2.1-03 对照原文件、历史资料和 Git 状态。实际核对通过九份模板、八个索引目标、13 个原批次、14 包名称与耗时、六关节名称与角度、8 条 TF 及 9 帧、19 个命令编号位（含待核实的 018）、52 项有映射的知识点、检查点及回滚、错误和警告。MIG-001/002 内容与 AGENTS.md 保持原样，Git 状态一致。
- 验证状态为**文件补录已验证**。历史实验结果沿用各批次所列的证据状态，历史命令未重跑。下一步从 HUM-028.8.2.4.3 核对 roarm_driver 实际安装前缀和生成脚本，见 [正式课程续接](NEXT_TASK.md#mig-013-正式课程续接)。

## HUM-028.8.2.4.3 安装路径和可执行脚本验证

- 日期为 2026-11-29。验证状态为**已验证**。目的是定位 roarm_driver 的安装前缀并读取生成的启动脚本。
- HUM-028.8.2.4.3-01 在同一 Bash 中用 `source /opt/ros/humble/setup.bash` 加载 Humble，再用 `source install/setup.bash` 加载工作空间。用 `printf` 显示两个变量，实测 `ROS_DISTRO=humble`，`AMENT_PREFIX_PATH` 包含 `~/roarm_ws/install/roarm_driver` 及 `/opt/ros/humble`。

### HUM-028.8.2.4.3-02

命令为 `ros2 pkg prefix roarm_driver`。从当前 ROS2 环境查询 `roarm_driver` 的安装前缀，预期返回本地工作空间的包前缀。退出状态为 0。下方输出仅将个人主目录或所有者字段脱敏。

```text
~/roarm_ws/install/roarm_driver
```

### HUM-028.8.2.4.3-03

命令为 `ls -lh ~/roarm_ws/install/roarm_driver/lib/roarm_driver`。`-l` 显示类型、权限与所有者，`-h` 使用便于阅读的大小单位，预期列出启动脚本。退出状态为 0。下方输出仅将个人主目录或所有者字段脱敏。

```text
total 4.0K
-rwxr-xr-x 1 <用户> <组> 962 Nov 28 16:02 roarm_driver
```

### HUM-028.8.2.4.3-04

命令为 `cat -n ~/roarm_ws/install/roarm_driver/lib/roarm_driver/roarm_driver`。`-n` 给每行加行号，预期读取启动脚本及其入口加载逻辑。退出状态为 0。

```text
     1	#!/usr/bin/python3
     2	# EASY-INSTALL-ENTRY-SCRIPT: 'roarm-driver','console_scripts','roarm_driver'
     3	import re
     4	import sys
     5	
     6	# for compatibility with easy_install; see #2198
     7	__requires__ = 'roarm-driver'
     8	
     9	try:
    10	    from importlib.metadata import distribution
    11	except ImportError:
    12	    try:
    13	        from importlib_metadata import distribution
    14	    except ImportError:
    15	        from pkg_resources import load_entry_point
    16	
    17	
    18	def importlib_load_entry_point(spec, group, name):
    19	    dist_name, _, _ = spec.partition('==')
    20	    matches = (
    21	        entry_point
    22	        for entry_point in distribution(dist_name).entry_points
    23	        if entry_point.group == group and entry_point.name == name
    24	    )
    25	    return next(matches).load()
    26	
    27	
    28	globals().setdefault('load_entry_point', importlib_load_entry_point)
    29	
    30	
    31	if __name__ == '__main__':
    32	    sys.argv[0] = re.sub(r'(-script\.pyw?|\.exe)?$', '', sys.argv[0])
    33	    sys.exit(load_entry_point('roarm-driver', 'console_scripts', 'roarm_driver')())
```

- 实测脚本为普通文件，权限为 `-rwxr-xr-x`，大小 962 字节。脚本声明 `/usr/bin/python3`，按发行包 `roarm-driver`、入口组 `console_scripts` 和名称 `roarm_driver` 查找入口，并在直接执行时调用该入口。
- 静态阅读可判断这是生成的启动包装脚本。实际入口解析、模块导入、节点启动及驱动行为未验证。三条命令均成功，无实验错误。
- 下一课为 HUM-028.8.2.5，学习 `__init__.py`，状态为**待完成**。

## HUM-028.8.2.5.1 读取 RD-005

- 日期为 2026-11-29。目标为只读检查 `src/roarm_main/roarm_driver/roarm_driver/__init__.py` 的路径、权限、大小和内容。
- 四条命令在同一个 Bash 中依次执行。以下记录中的主目录和所有者字段已脱敏。

- HUM-028.8.2.5.1-01 执行 `cd ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver`。切换到 Python 软件包目录。成功时通常无输出。退出状态为 0。 实际输出为空。
- HUM-028.8.2.5.1-02 执行 `pwd`。显示当前目录的绝对路径，预期为上一步的目标目录。退出状态为 0。

  ```text
  ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver
  ```
- HUM-028.8.2.5.1-03 执行 `ls -lh __init__.py`。`-l` 显示详细属性，`-h` 使用便于阅读的大小单位，预期显示文件类型、权限和大小。退出状态为 0。

  ```text
  -rw-r--r-- 1 <用户> <组> 0 Nov 28 14:42 __init__.py
  ```
- HUM-028.8.2.5.1-04 执行 `cat -n __init__.py`。`-n` 为输出的每行编号，预期读取文件内容。空文件无输出。退出状态为 0。 实际输出为空。

- **已验证**。RD-005 是 0 字节普通文件，权限为 `-rw-r--r--`，即 0644。读取成功且没有任何内容。四条命令均成功，无实验错误。
- 下一步暂停在 HUM-028.8.2.5.2，等待 ChatGPT 讲解。

## HUM-028.8.2.5.3 Python 软件包发现实验

- 日期为 2026-11-29。目的是用当前 Humble 和工作空间环境查询顶层 Python 包的 ModuleSpec。涉及 Humble 的 setup.bash、工作空间的 install/setup.bash 和规格中报告的 build 目录内 `__init__.py`。
- HUM-028.8.2.5.2 已完成理论学习。RD-005 是空的 `__init__.py`，常规包可以使用它标记包目录。导入常规包时会执行包初始化文件，空文件没有自定义初始化语句。脚本用于执行任务，库供其他代码复用。包发现、包初始化及实际驱动模块执行分别是不同阶段。
- 四条命令在同一 Bash 执行，操作编号依次为 HUM-028.8.2.5.3-01 至 HUM-028.8.2.5.3-04。命令用途详见 [命令记录](COMMANDS.md#hum-0288253-软件包发现命令)。

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
python3 -B - <<'PY'
import importlib.util

spec = importlib.util.find_spec("roarm_driver")

print("Package spec:", spec)

if spec is not None:
    print("Origin:", spec.origin)
    print("Search locations:", spec.submodule_search_locations)
PY
```

实际输出中个人主目录已脱敏。方括号为外部 Shell 记录的退出状态，前三条命令无输出。

```text
[1 exit=0]
[2 exit=0]
[3 exit=0]
Package spec: ModuleSpec(name='roarm_driver', loader=<_frozen_importlib_external.SourceFileLoader object at 0x79261ecd72b0>, origin='~/roarm_ws/build/roarm_driver/roarm_driver/__init__.py', submodule_search_locations=['~/roarm_ws/build/roarm_driver/roarm_driver'])
Origin: ~/roarm_ws/build/roarm_driver/roarm_driver/__init__.py
Search locations: ['~/roarm_ws/build/roarm_driver/roarm_driver']
[4 exit=0]
```

- **已验证**。顶层包可发现，实测加载器为 SourceFileLoader，来源和搜索目录都位于 `build/roarm_driver/roarm_driver`。这是本次发现查询报告的路径，尚未解析该路径的符号链接关系、执行包初始化或导入驱动模块。四条命令均成功。
- 暂停在 HUM-028.8.2.5.3 实验结束处，等待 ChatGPT 分析结果。HUM-028.8.2.6 待完成。

## HUM-028.8.2.5.4 验证 Python 包与 symlink-install 路径

2026-11-29，目的为只读核对上一次 ModuleSpec 报告的路径。涉及 `build/roarm_driver/roarm_driver`、源码中的 RD-005 和当前 Shell 的 Python 搜索路径。

HUM-028.8.2.5.4-00 同一 Bash 先以 `cd ~/roarm_ws` 切换工作目录，再执行 `source /opt/ros/humble/setup.bash` 和 `source install/setup.bash`，预期依次加载基础与工作空间环境。三条均成功。

### HUM-028.8.2.5.4-01

`-l` 显示详细属性，`-d` 检查目录项本身，预期可识别目录项类型及链接目标。

```bash
ls -ld ~/roarm_ws/build/roarm_driver/roarm_driver
```

### HUM-028.8.2.5.4-02

`-f` 逐级解析符号链接，预期输出初始化文件的规范绝对路径。

```bash
readlink -f ~/roarm_ws/build/roarm_driver/roarm_driver/__init__.py
```

### HUM-028.8.2.5.4-03

`-B` 禁止写出字节码缓存，`-` 从标准输入执行 Here Document，预期按索引列出 `sys.path`。

```bash
python3 -B - <<'PY'
import sys

for index, path in enumerate(sys.path):
    print(index, path)
PY
```

### HUM-028.8.2.5.4-04

`printenv PYTHONPATH` 输出已导出的 Python 搜索路径，预期可对照工作空间路径。

```bash
printenv PYTHONPATH
```

实际输出如下，个人主目录及所有者字段已脱敏。方括号为实验标签和退出状态。

```text
[1]
lrwxrwxrwx 1 <用户> <组> 63 Nov 28 16:02 ~/roarm_ws/build/roarm_driver/roarm_driver -> ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver
[exit=0]
[2]
~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver/__init__.py
[exit=0]
[3]
0 
1 ~/roarm_ws/install/moveit_task_constructor_core/local/lib/python3.10/dist-packages
2 ~/roarm_ws/install/roarm_msgs/local/lib/python3.10/dist-packages
3 ~/roarm_ws/build/roarm_driver
4 ~/roarm_ws/install/roarm_driver/lib/python3.10/site-packages
5 ~/roarm_ws/install/moveit_task_constructor_msgs/local/lib/python3.10/dist-packages
6 /opt/ros/humble/lib/python3.10/site-packages
7 /opt/ros/humble/local/lib/python3.10/dist-packages
8 /usr/lib/python310.zip
9 /usr/lib/python3.10
10 /usr/lib/python3.10/lib-dynload
11 ~/.local/lib/python3.10/site-packages
12 /usr/local/lib/python3.10/dist-packages
13 /usr/lib/python3/dist-packages
[exit=0]
[4]
~/roarm_ws/install/moveit_task_constructor_core/local/lib/python3.10/dist-packages:~/roarm_ws/install/roarm_msgs/local/lib/python3.10/dist-packages:~/roarm_ws/build/roarm_driver:~/roarm_ws/install/roarm_driver/lib/python3.10/site-packages:~/roarm_ws/install/moveit_task_constructor_msgs/local/lib/python3.10/dist-packages:/opt/ros/humble/lib/python3.10/site-packages:/opt/ros/humble/local/lib/python3.10/dist-packages
[exit=0]
```

**已验证**。build 中的包目录是符号链接，指向 `src/roarm_main/roarm_driver/roarm_driver`。其 `__init__.py` 最终解析到该源码目录下的 RD-005。sys.path 第 3 项是 `build/roarm_driver`，第 4 项为包的 install site-packages，PYTHONPATH 也以这个相对顺序列出两项。sys.path 第 0 项为空字符串。

**解释**。结合 HUM-028.8.2.5.3 的 ModuleSpec，Python 从 build 路径发现包，文件系统将它解析到源码目录。实测布局与既有 symlink-install 构建记录一致，本次没有追踪各环境钩子的注入过程。四项命令均成功，无实验错误。暂停等待 ChatGPT 分析，HUM-028.8.2.6 待完成。

## HUM-028.8.2.6.1 读取 RD-006 与声明索引

- 日期为 2026-11-29。目的为只读获取 `src/roarm_main/roarm_driver/roarm_driver/roarm_driver.py` 的文件信息和带行号源码，建立类和函数索引。
- HUM-028.8.2.5.4 理论分析已归档。`find_spec()` 报告从 `build/roarm_driver` 发现的路径，`readlink -f` 解析目录符号链接后落到 `src/` 中的 RD-005。`sys.path` 中 build 路径排在该包安装的 site-packages 之前，与 `PYTHONPATH` 中的相对顺序及既有 `--symlink-install` 构建记录一致。具体注入路径的环境钩子仍未追踪。Python 软件包基础课程至此结束。

- HUM-028.8.2.6.1-01 执行 `cd ~/roarm_ws/src/roarm_main/roarm_driver/roarm_driver`。切换到源码包目录，成功时无输出。退出状态为 0。
- HUM-028.8.2.6.1-02 执行 `ls -lh roarm_driver.py`。`-l` 显示文件属性，`-h` 用便于阅读的单位显示大小，预期列出文件。退出状态为 0。
- HUM-028.8.2.6.1-03 执行 `wc -l roarm_driver.py`。`-l` 统计换行符，预期输出计数和文件名。退出状态为 0。
- HUM-028.8.2.6.1-04 执行 `cat -n roarm_driver.py`。`-n` 给每行编号，预期输出全部源码。退出状态为 0。
- HUM-028.8.2.6.1-05 执行 `grep -nE '^[[:space:]]*(class|def|async def)[[:space:]]' roarm_driver.py`。`-n` 显示匹配行号，`-E` 使用扩展正则，匹配行首缩进后的类或函数声明。退出状态为 0。

同一 Bash 的完整输出如下。所有者和组字段已脱敏，数字标签和退出状态来自外层 Shell，随后五段依次对应操作 01 至 05。

```text
[1]
[exit=0]
[2]
-rw-r--r-- 1 <用户> <组> 2.9K Nov 28 14:42 roarm_driver.py
[exit=0]
[3]
82 roarm_driver.py
[exit=0]
[4]
     1	import rclpy
     2	from rclpy.node import Node
     3	from serial import SerialException
     4	from sensor_msgs.msg import JointState
     5	from std_msgs.msg import Float32
     6	import os
     7	from roarm_sdk.roarm import roarm
     8	
     9	class RoarmDriver(Node):
    10	    def __init__(self):
    11	        super().__init__('roarm_driver')
    12	        self.declare_parameter('serial_port', '/dev/ttyUSB0')
    13	        self.declare_parameter('baud_rate', 115200)
    14	        serial_port_name = self.get_parameter('serial_port').value
    15	        baud_rate = self.get_parameter('baud_rate').value
    16	        self.roarm_type = os.environ['ROARM_MODEL']
    17	        self.roarm = roarm(roarm_type=self.roarm_type, port=serial_port_name, baudrate=baud_rate)
    18	        
    19	        self.joint_states_sub = self.create_subscription(JointState, 'joint_states', self.joint_states_callback, 10)    
    20	        self.led_ctrl_sub = self.create_subscription(Float32, 'led_ctrl', self.led_ctrl_callback, 10)
    21	        
    22	    def handle_m2_joint_states(self,name,position):
    23	        base = position[name.index('base_link_to_link1')]
    24	        shoulder = position[name.index('link1_to_link2')]
    25	        elbow =  position[name.index('link2_to_link3')]
    26	        hand =  position[name.index('link3_to_gripper_link')]
    27	                
    28	        radians = [base, shoulder, elbow, hand]  
    29	        return radians
    30	    
    31	    def handle_m3_joint_states(self,name,position):
    32	        base = position[name.index('base_link_to_link1')]
    33	        shoulder = position[name.index('link1_to_link2')]
    34	        elbow =  position[name.index('link2_to_link3')]
    35	        wrist =  position[name.index('link3_to_link4')]
    36	        roll = position[name.index('link4_to_link5')] 
    37	        hand =  position[name.index('link5_to_gripper_link')]
    38	                
    39	        radians = [base, shoulder, elbow, wrist, roll, hand]  
    40	        return radians
    41	        
    42	    def joint_states_callback(self, msg):
    43	
    44	        header = {
    45	            'stamp': {
    46	                'sec': msg.header.stamp.sec,
    47	                'nanosec': msg.header.stamp.nanosec,
    48	            },
    49	            'frame_id': msg.header.frame_id,
    50	        }
    51	        
    52	        name = msg.name
    53	        position = msg.position
    54	        velocity = msg.velocity
    55	        effort = msg.effort
    56	
    57	        switch_dict = {
    58	            "roarm_m2": self.handle_m2_joint_states,
    59	            "roarm_m3": self.handle_m3_joint_states,
    60	        }
    61	        radians = switch_dict[self.roarm_type](name,position)   
    62	        
    63	        try:
    64	            self.roarm.joints_radian_ctrl(radians=radians,speed=1000,acc=50)
    65	            self.roarm.feedback_get()
    66	        except SerialException as e:
    67	            self.get_logger().error(f"{e}")
    68	            
    69	    def led_ctrl_callback(self, msg):
    70	        led = msg.data
    71	        self.roarm.led_ctrl(led=led)
    72	        
    73	def main(args=None):
    74	    rclpy.init(args=args)
    75	    roarm_driver = RoarmDriver()
    76	    rclpy.spin(roarm_driver)
    77	    roarm_driver.destroy_node()
    78	    rclpy.shutdown()
    79	
    80	if __name__ == '__main__':
    81	    main()
    82	
[exit=0]
[5]
9:class RoarmDriver(Node):
10:    def __init__(self):
22:    def handle_m2_joint_states(self,name,position):
31:    def handle_m3_joint_states(self,name,position):
42:    def joint_states_callback(self, msg):
69:    def led_ctrl_callback(self, msg):
73:def main(args=None):
[exit=0]
```

- **已验证**。文件大小显示为 2.9K，权限 0644，源码编号连续为 1 至 82，发现 1 个类、5 个方法和 1 个模块级函数。五项操作全部成功，无实验错误。
- 尚未验证运行时行为、ROS2 通信和硬件交互。驱动未导入或执行，未调用 main()。
- 下一步暂停在 **HUM-028.8.2.6.2**，等待讲解。该步骤待完成。

## HUM-028.8.2.6.2 RD-006 理论学习

基于上一课保存的完整 82 行源码。状态为**已完成**，运行时仍未验证。

| 行范围 | 结构 |
| --- | --- |
| 1–8 | 模块导入 |
| 9–21 | 类定义与初始化 |
| 22–30 | M2 关节处理 |
| 31–41 | M3 关节处理 |
| 42–68 | 关节状态回调与控制 |
| 69–72 | LED 控制 |
| 73–79 | main 函数 |
| 80–82 | 程序入口判断 |

| 原编号 | 行号 | 声明 |
| --- | ---: | --- |
| RD-006-C01 | 9 | `RoarmDriver` |
| RD-006-F01 | 10 | `__init__` |
| RD-006-F02 | 22 | `handle_m2_joint_states` |
| RD-006-F03 | 31 | `handle_m3_joint_states` |
| RD-006-F04 | 42 | `joint_states_callback` |
| RD-006-F05 | 69 | `led_ctrl_callback` |
| RD-006-F06 | 73 | `main` |

静态风险见 [错误记录](ERRORS.md#hum-0288262-rd-006-静态风险)。

## HUM-028.8.2.7.1 驱动依赖查找

2026-11-29。同一 Bash 中执行。目的为静态读取 RD-006 导入声明并核对 Python 规格、发行包元数据及 ROS2 安装前缀。前三条准备命令切换工作目录并加载 Humble 和项目环境，编号 HUM-028.8.2.7.1-00。输出标签 4 至 7 对应操作 01 至 04，标签 8 至 10 对应操作 05。

- HUM-028.8.2.7.1-01 用 sed 的 `-n` 关闭默认打印，`1,7p` 输出前七行，预期显示依赖导入声明。 实测命令退出 0。
- HUM-028.8.2.7.1-02 用 `--version` 查询当前 Python 版本。 实测命令退出 0。
- HUM-028.8.2.7.1-03 用 `-B` 禁止写出字节码缓存、用 `-` 从标准输入执行，查询六个顶层规格及位置。 实测命令退出 0。
- HUM-028.8.2.7.1-04 用 `-m pip show` 查询两项已安装的发行包元数据。 实测命令退出 0。
- HUM-028.8.2.7.1-05 用 `ros2 pkg prefix` 分别查询三项 ROS2 软件包的安装前缀。 实测三条命令均退出 0。

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
sed -n '1,7p' src/roarm_main/roarm_driver/roarm_driver/roarm_driver.py
python3 --version
python3 -B - <<'PY'
import importlib.util

modules = [
    "rclpy",
    "serial",
    "sensor_msgs",
    "std_msgs",
    "os",
    "roarm_sdk",
]

for name in modules:
    spec = importlib.util.find_spec(name)
    print("Module:", name)
    print("Found:", spec is not None)
    if spec is not None:
        print("Origin:", spec.origin)
        print("Search locations:", spec.submodule_search_locations)
    print()
PY
python3 -m pip show roarm-sdk pyserial
ros2 pkg prefix rclpy
ros2 pkg prefix sensor_msgs
ros2 pkg prefix std_msgs
```

实际输出如下，个人目录与邮箱已脱敏，方括号为外层 Shell 的命令和退出状态标签。

```text
[1]
[exit=0]
[2]
[exit=0]
[3]
[exit=0]
[4]
import rclpy
from rclpy.node import Node
from serial import SerialException
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32
import os
from roarm_sdk.roarm import roarm
[exit=0]
[5]
Python 3.10.12
[exit=0]
[6]
Module: rclpy
Found: True
Origin: /opt/ros/humble/local/lib/python3.10/dist-packages/rclpy/__init__.py
Search locations: ['/opt/ros/humble/local/lib/python3.10/dist-packages/rclpy']

Module: serial
Found: True
Origin: /usr/lib/python3/dist-packages/serial/__init__.py
Search locations: ['/usr/lib/python3/dist-packages/serial']

Module: sensor_msgs
Found: True
Origin: /opt/ros/humble/local/lib/python3.10/dist-packages/sensor_msgs/__init__.py
Search locations: ['/opt/ros/humble/local/lib/python3.10/dist-packages/sensor_msgs']

Module: std_msgs
Found: True
Origin: /opt/ros/humble/local/lib/python3.10/dist-packages/std_msgs/__init__.py
Search locations: ['/opt/ros/humble/local/lib/python3.10/dist-packages/std_msgs']

Module: os
Found: True
Origin: /usr/lib/python3.10/os.py
Search locations: None

Module: roarm_sdk
Found: True
Origin: ~/.local/lib/python3.10/site-packages/roarm_sdk/__init__.py
Search locations: ['~/.local/lib/python3.10/site-packages/roarm_sdk']

[exit=0]
[7]
WARNING: The directory '~/.cache/pip' or its parent directory is not owned or is not writable by the current user. The cache has been disabled. Check the permissions and owner of that directory. If executing pip with sudo, you should use sudo's -H flag.
Name: roarm_sdk
Version: 0.1.0
Summary: waveshare roarm sdk.
Home-page: https://github.com/waveshareteam/waveshare_roarm_sdk.git
Author: waveshareteam
Author-email: <已脱敏>
License: 
Location: ~/.local/lib/python3.10/site-packages
Requires: pyserial, requests, simplejson
Required-by: 
---
Name: pyserial
Version: 3.5
Summary: Python Serial Port Extension
Home-page: https://github.com/pyserial/pyserial
Author: Chris Liechti
Author-email: <已脱敏>
License: BSD
Location: /usr/lib/python3/dist-packages
Requires: 
Required-by: roarm_sdk
[exit=0]
[8]
/opt/ros/humble
[exit=0]
[9]
/opt/ros/humble
[exit=0]
[10]
/opt/ros/humble
[exit=0]
```

- **已验证**。Python 3.10.12，六项顶层规格均存在，os 的子模块搜索路径为 None。roarm_sdk 0.1.0 位于用户级安装目录，pyserial 3.5 位于系统 dist-packages。rclpy、sensor_msgs、std_msgs 的 ROS2 前缀均为 /opt/ros/humble。
- pip 缓存不可写或所有者不符，缓存被禁用，元数据查询仍退出 0。权限未调整。
- 具体导入符号、实际驱动导入、SDK 初始化、串口及机械臂运行未验证。暂停等待讲解。

## HUM-028.8.2.7.2 七条导入语句理论

状态为**已完成**。根据 RD-006 逐行登记。

- 第 1 行 `rclpy` 是 ROS2 Python 客户端库，第 74、76、78 行用到 `init`、`spin`、`shutdown`。
- 第 2 行 `Node` 是 ROS2 节点父类，第 9 行 `RoarmDriver` 继承它。
- 第 3 行 `SerialException` 是串口异常类，第 66 行用于捕获异常。
- 第 4 行 `JointState` 是关节状态消息，第 19 行用于订阅。
- 第 5 行 `Float32` 是 32 位浮点消息，第 20 行用于 LED 订阅。
- 第 6 行 `os` 是 Python 标准库，第 16 行用于读取 `ROARM_MODEL`。
- 第 7 行 `roarm` 是 SDK 导入对象，第 17 行通过它创建 SDK 对象。其具体类型及内部实现待检查。

## HUM-028.8.2.7.3 依赖模块导入与接口验证

2026-11-29。目的为验证前六条导入、消息字段与默认对象、环境变量、SDK 文件列表和 pip 缓存目录属性。SDK 内容检查限于目录项。同一 Bash 中执行，管道启用 pipefail。涉及 Humble 与工作空间环境脚本、SDK 目录及缓存目录。

### HUM-028.8.2.7.3-00

切换工作目录，使用 source 在当前 Bash 依次加载 Humble 和工作空间。

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
```

### HUM-028.8.2.7.3-01

导入前六项依赖，打印文件位置或类对象。 Python 的 `-B` 禁止写出字节码缓存，`-` 从 Here Document 提供的标准输入读取代码。

```bash
python3 -B - <<'PY'
import rclpy
from rclpy.node import Node
from serial import SerialException
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32
import os

print("rclpy:", rclpy.__file__)
print("Node:", Node)
print("SerialException:", SerialException)
print("JointState:", JointState)
print("Float32:", Float32)
print("os:", os.__file__)
PY
```

### HUM-028.8.2.7.3-02

调用消息类型的 get_fields_and_field_types()，预期返回字段及类型。 Python 的 `-B` 禁止写出字节码缓存，`-` 从 Here Document 提供的标准输入读取代码。

```bash
python3 -B - <<'PY'
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32

print("JointState fields:")
print(JointState.get_fields_and_field_types())

print("Float32 fields:")
print(Float32.get_fields_and_field_types())
PY
```

### HUM-028.8.2.7.3-03

实例化消息并打印默认内容。 Python 的 `-B` 禁止写出字节码缓存，`-` 从 Here Document 提供的标准输入读取代码。

```bash
python3 -B - <<'PY'
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32

joint_msg = JointState()
float_msg = Float32()

print("Default JointState:")
print(joint_msg)

print("Default Float32:")
print(float_msg)
PY
```

### HUM-028.8.2.7.3-04

export 为当前会话及子进程设置环境变量，随后读取直接索引、get 和缺省值。 Python 的 `-B` 禁止写出字节码缓存，`-` 从 Here Document 提供的标准输入读取代码。

```bash
export ROARM_MODEL=roarm_m3
python3 -B - <<'PY'
import os

print("ROARM_MODEL:", os.environ["ROARM_MODEL"])
print("Using get:", os.environ.get("ROARM_MODEL"))
print("Missing variable:", os.environ.get("ROS_LEARNING_TEST_MISSING", "NOT SET"))
PY
```

### HUM-028.8.2.7.3-05

ls -la 显示全部项目及属性，find 用 -type f 与 -name 筛选 Python 普通文件，sort 排序。

```bash
ls -la ~/.local/lib/python3.10/site-packages/roarm_sdk
find ~/.local/lib/python3.10/site-packages/roarm_sdk -type f -name '*.py' | sort
```

### HUM-028.8.2.7.3-06

id 显示 UID、GID 和所属组，ls -ld 查看目录项本身的属性。

```bash
id
ls -ld "$HOME" "$HOME/.cache" "$HOME/.cache/pip"
```

实际终端输出如下，个人主目录和账户名已脱敏。方括号标签为组号、组内序号和退出状态。

```text
[0.1]
[exit=0]
[0.2]
[exit=0]
[0.3]
[exit=0]
[1.1]
rclpy: /opt/ros/humble/local/lib/python3.10/dist-packages/rclpy/__init__.py
Node: <class 'rclpy.node.Node'>
SerialException: <class 'serial.serialutil.SerialException'>
JointState: <class 'sensor_msgs.msg._joint_state.JointState'>
Float32: <class 'std_msgs.msg._float32.Float32'>
os: /usr/lib/python3.10/os.py
[exit=0]
[2.1]
JointState fields:
{'header': 'std_msgs/Header', 'name': 'sequence<string>', 'position': 'sequence<double>', 'velocity': 'sequence<double>', 'effort': 'sequence<double>'}
Float32 fields:
{'data': 'float'}
[exit=0]
[3.1]
Default JointState:
sensor_msgs.msg.JointState(header=std_msgs.msg.Header(stamp=builtin_interfaces.msg.Time(sec=0, nanosec=0), frame_id=''), name=[], position=[], velocity=[], effort=[])
Default Float32:
std_msgs.msg.Float32(data=0.0)
[exit=0]
[4.1]
[exit=0]
[4.2]
ROARM_MODEL: roarm_m3
Using get: roarm_m3
Missing variable: NOT SET
[exit=0]
[5.1]
total 64
drwxr-xr-x 3 <用户> <组>  4096 Nov 28 15:08 .
drwxr-xr-x 6 <用户> <组>  4096 Nov 28 15:08 ..
-rw-r--r-- 1 <用户> <组>   469 Nov 28 15:08 __init__.py
drwxr-xr-x 2 <用户> <组>  4096 Nov 28 15:08 __pycache__
-rw-r--r-- 1 <用户> <组> 14006 Nov 28 15:08 common.py
-rw-r--r-- 1 <用户> <组> 10869 Nov 28 15:08 generate.py
-rw-r--r-- 1 <用户> <组>   757 Nov 28 15:08 logger.py
-rw-r--r-- 1 <用户> <组>  6935 Nov 28 15:08 roarm.py
-rw-r--r-- 1 <用户> <组>  7150 Nov 28 15:08 utils.py
[exit=0]
[5.2]
~/.local/lib/python3.10/site-packages/roarm_sdk/__init__.py
~/.local/lib/python3.10/site-packages/roarm_sdk/common.py
~/.local/lib/python3.10/site-packages/roarm_sdk/generate.py
~/.local/lib/python3.10/site-packages/roarm_sdk/logger.py
~/.local/lib/python3.10/site-packages/roarm_sdk/roarm.py
~/.local/lib/python3.10/site-packages/roarm_sdk/utils.py
[exit=0]
[6.1]
uid=1000(<用户>) gid=1000(<用户>) groups=1000(<用户>),65534(nogroup)
[exit=0]
[6.2]
drwxr-x--- 12 <用户> <组> 4096 Nov 29 21:37 ~
drwx------  3 <用户> <组> 4096 Nov 28 15:08 ~/.cache
drwxr-xr-x  3 <用户> <组> 4096 Nov 28 15:08 ~/.cache/pip
[exit=0]
```

- **已验证**。所有命令退出 0，六条导入成功，JointState 和 Float32 字段与默认实例均已观察。实验 Shell 读取到 roarm_m3，缺失测试键使用 NOT SET。
- SDK 目录列出六个 Python 普通文件。三个目录均存在，显示所有者 UID 1000 所对应的账户与当前 UID 一致，模式分别为 0750、0700、0755。前课 pip 缓存提示的具体原因、实际写入能力仍未验证，本次无权限修复。
- SDK 导入对象类型和内部实现、ROS2 节点与通信、串口及硬件运行均未验证。暂停在 **HUM-028.8.2.7.4**，等待 ChatGPT 分析。

## HUM-028.8.2.7.4 理论归档

SDK 字节数来自 HUM-028.8.2.7.3 文件属性，行数来自本次 wc。

| 原编号 | 文件 | 字节 | 行数 |
| --- | --- | ---: | ---: |
| SDK-001 | __init__.py | 469 | 22 |
| SDK-002 | common.py | 14006 | 371 |
| SDK-003 | generate.py | 10869 | 314 |
| SDK-004 | logger.py | 757 | 24 |
| SDK-005 | roarm.py | 6935 | 196 |
| SDK-006 | utils.py | 7150 | 137 |

前六条 import 已验证，第七条尚未验证。pip 缓存警告根因未确定。

## HUM-028.8.2.7.5 RoArm SDK 入口源码静态检查

2026-11-29。目的为静态检查已安装 SDK 的入口、接口位置及文件依赖。

### HUM-028.8.2.7.5-01

切换 SDK 目录并用 pwd 核对绝对路径，实测组内命令均退出 0。

```bash
cd ~/.local/lib/python3.10/site-packages/roarm_sdk
pwd
```

### HUM-028.8.2.7.5-02

-l 统计六个文件的换行数，实测组内命令均退出 0。

```bash
wc -l __init__.py common.py generate.py logger.py roarm.py utils.py
```

### HUM-028.8.2.7.5-03

-n 完整读取 SDK-001 并加行号，实测组内命令均退出 0。

```bash
cat -n __init__.py
```

### HUM-028.8.2.7.5-04

-n 完整读取 SDK-005 并加行号，实测组内命令均退出 0。

```bash
cat -n roarm.py
```

### HUM-028.8.2.7.5-05

-nE 使用行号与扩展正则查找声明，实测组内命令均退出 0。

```bash
grep -nE '^[[:space:]]*(class|def|async def)[[:space:]]' roarm.py
```

### HUM-028.8.2.7.5-06

-nE 定位三项接口的声明和引用，实测组内命令均退出 0。

```bash
grep -nE 'joints_radian_ctrl|feedback_get|led_ctrl' roarm.py common.py generate.py utils.py
```

### HUM-028.8.2.7.5-07

-nE 查找六个文件的 import/from 行，实测组内命令均退出 0。

```bash
grep -nE '^[[:space:]]*(import|from)[[:space:]]' __init__.py roarm.py common.py generate.py logger.py utils.py
```

实测输出如下。外层 Shell 添加组号及退出状态，档案中个人主目录和源码邮箱字段已脱敏。

```text
[1.1]
[exit=0]
[1.2]
~/.local/lib/python3.10/site-packages/roarm_sdk
[exit=0]
[2.1]
   22 __init__.py
  371 common.py
  314 generate.py
   24 logger.py
  196 roarm.py
  137 utils.py
 1064 total
[exit=0]
[3.1]
     1	# coding=utf-8
     2	
     3	from __future__ import absolute_import
     4	import datetime
     5	from roarm_sdk.roarm import roarm
     6	from roarm_sdk.generate import CommandGenerator
     7	from roarm_sdk import utils
     8	
     9	__all__ = [   
    10	    "roarm",
    11	    "CommandGenerator",
    12	    "utils"
    13	]
    14	
    15	__version__ = "0.1.0" 
    16	__author__ = "waveshareteam"
    17	__email__ = "<已脱敏>"
    18	__git_url__ = "https://github.com/waveshareteam/waveshare_roarm_sdk.git"
    19	__copyright__ = "".format(
    20	    datetime.datetime.now().year
    21	)
    22	
[exit=0]
[4.1]
     1	# coding=utf-8
     2	
     3	from __future__ import division
     4	import time
     5	import threading
     6	import serial
     7	import requests
     8	import json
     9	
    10	from roarm_sdk.generate import CommandGenerator
    11	from roarm_sdk.common import JsonCmd, write, read
    12	from roarm_sdk.utils import calibration_parameters
    13	
    14	
    15	class roarm(CommandGenerator):
    16	    """
    17	    Roarm Python API communication class.
    18	    """
    19	    def __init__(self, roarm_type=None, port=None, baudrate=115200, host=None, timeout=0.1, debug=False, thread_lock=True):
    20	        """
    21	        Args:
    22	            roarm_type    : port string
    23	            port          : port string
    24	            baudrate      : baud rate string, default '115200'
    25	            host          : host string
    26	            timeout       : default 0.1
    27	            debug         : whether show debug info
    28	        """
    29	        self.type = roarm_type
    30	        super(roarm, self).__init__(self.type,debug)
    31	        self.calibration_parameters = calibration_parameters
    32	        self.thread_lock = thread_lock
    33	        self.host =None            
    34	        self.stop_flag = False
    35	        self.base_controller = None
    36	
    37	        if thread_lock:
    38	            self.lock = threading.Lock()
    39	        if host:
    40	            self.host = host
    41	        else:    
    42	            self._serial_port = serial.Serial()
    43	            self._serial_port.port = port
    44	            self._serial_port.baudrate = baudrate
    45	            self._serial_port.timeout = timeout
    46	            self._serial_port.rts = False
    47	            self._serial_port.open() 
    48	
    49	    _write = write
    50	    _read = read
    51	
    52	    def _mesg(self, genre, *args):
    53	        """
    54	        Args:
    55	            genre: command type (Command)
    56	            *args: other data.
    57	                   It is converted to octal by default.
    58	                   If the data needs to be encapsulated into hexadecimal,
    59	                   the array is used to include them. (Data cannot be nested)
    60	        """
    61	        real_command = super(roarm, self)._mesg(genre, *args)  
    62	        if self.thread_lock:
    63	            with self.lock:
    64	                return self._res(real_command, genre)
    65	        else:
    66	            return self._res(real_command, genre)
    67	
    68	    def _res(self, real_command, genre):
    69	        try_count = 0
    70	        while try_count < 10:     
    71	            if self.host:
    72	                url = f"http://{self.host}/js?json={real_command.decode()}"
    73	                response = requests.get(url)
    74	                if genre != JsonCmd.FEEDBACK_GET:
    75	                    data = real_command
    76	                else:                                
    77	                    data = json.loads(response.text)
    78	            else:
    79	                self._write(real_command)
    80	                if genre != JsonCmd.FEEDBACK_GET:
    81	                    data = real_command
    82	                else:          
    83	                    data = self._read(genre)   
    84	                
    85	            if data is not None and data != b'':
    86	                break
    87	            try_count += 1
    88	        else:
    89	            return -1
    90	              
    91	        res = self._process_received(data, genre)
    92	        if res is None:
    93	            return None
    94	        elif isinstance(res, list) and len(res) == 1:
    95	            return res[0]      
    96	            
    97	    def breath_led(self, duration=1.0, steps=10):
    98	        """Set breath_led
    99	        Args:
   100	            duration: breath duration, type: float
   101	            steps: breath steps, type: int
   102	        """
   103	        for i in range(steps + 1):
   104	            led = int((i / steps) * 255)  
   105	            self.led_ctrl(led=led)
   106	            time.sleep(duration / (2 * steps))  
   107	
   108	        for i in range(steps + 1):
   109	            led = int((1 - i / steps) * 255)  
   110	            self.led_ctrl(led=led)
   111	            time.sleep(duration / (2 * steps)) 
   112	        return 1 
   113	        
   114	    def listen_for_input(self):
   115	        input("Press any to stop data collection...\n")
   116	        self.stop_flag = True
   117	        
   118	    def drag_teach_start(self, filename):
   119	        """Start drag teach
   120	        Args:
   121	            filename: file to save data, type: str
   122	        """
   123	        self.torque_set(cmd=0) 
   124	        data = []
   125	        print(f"Starting data collection.")
   126	        input_thread = threading.Thread(target=self.listen_for_input)
   127	        input_thread.daemon = True 
   128	        input_thread.start()
   129	        print("Press any to stop data collection...\n")
   130	        while not self.stop_flag: 
   131	            radians = self.joints_radian_get()
   132	            record = {
   133	                "timestamped": time.time(),
   134	                "radians": radians
   135	            }
   136	            data.append(record)
   137	        try:
   138	            with open(filename, "w") as file:
   139	                json.dump(data, file, indent=4)
   140	            print(f"Data saved. Total {len(data)} records.")
   141	        except Exception as e:
   142	            print(f"Error saving data: {e}")
   143	
   144	    def drag_teach_replay(self, filename):
   145	        """Replay drag teach data 
   146	        Args:
   147	            filename: file to save data, type: str
   148	        """
   149	        try:
   150	            with open(filename, "r") as file:
   151	                data = json.load(file)
   152	        except (FileNotFoundError, json.JSONDecodeError):
   153	            print("Error: File not found or empty. Ensure data exists in the file.")
   154	            return
   155	
   156	        total_steps = len(data)
   157	
   158	        if total_steps < 2:
   159	            print("Error: Not enough data to calculate velocity and acceleration.")
   160	            return
   161	        switch_dict = {
   162	        "roarm_m2": [0, 0, 0, 0], 
   163	        "roarm_m3": [0, 0, 0, 0, 0, 0],
   164	        }
   165	        prev_speed = switch_dict[self.type]  
   166	
   167	        for i in range(1, total_steps):
   168	            record1 = data[i-1]
   169	            record2 = data[i]
   170	
   171	            timestamp1, radians1 = record1["timestamped"], record1["radians"]
   172	            timestamp2, radians2 = record2["timestamped"], record2["radians"]
   173	
   174	            time_diff = timestamp2 - timestamp1
   175	            if time_diff == 0:
   176	                print(f"Warning: Zero time difference at step {i}, skipping velocity and acceleration calculation.")
   177	                continue
   178	
   179	            radians_diff = [r2 - r1 for r1, r2 in zip(radians1, radians2)]    
   180	            angular_velocity = [r_diff / time_diff for r_diff in radians_diff]
   181	            speed = [abs(int(angular_vel * 2048 / 3.1415926)) for angular_vel in angular_velocity]           
   182	            acceleration = [abs(int((spd - prev_spd) / (100*time_diff))) if time_diff != 0 else 0 for spd, prev_spd in zip(speed, prev_speed)]
   183	            
   184	            for joint, radian, spd, acc in zip(range(1, len(prev_speed)+1), radians2, speed, acceleration):
   185	                if spd != 0:
   186	                    print(f"Speed for joint {joint}: {spd}, Acceleration: {acc}")
   187	                    self.joint_radian_ctrl(joint=joint, radian=radian, speed=spd, acc=acc)
   188	                    time.sleep(time_diff)
   189	            prev_speed = speed
   190	
   191	        print(f"Replayed {total_steps} steps from {filename}.")
   192	
   193	    def disconnect(self):
   194	        """Disconnect from the roarm 
   195	        """
   196	        self._serial_port.close()
[exit=0]
[5.1]
15:class roarm(CommandGenerator):
19:    def __init__(self, roarm_type=None, port=None, baudrate=115200, host=None, timeout=0.1, debug=False, thread_lock=True):
52:    def _mesg(self, genre, *args):
68:    def _res(self, real_command, genre):
97:    def breath_led(self, duration=1.0, steps=10):
114:    def listen_for_input(self):
118:    def drag_teach_start(self, filename):
144:    def drag_teach_replay(self, filename):
193:    def disconnect(self):
[exit=0]
[6.1]
roarm.py:105:            self.led_ctrl(led=led)
roarm.py:110:            self.led_ctrl(led=led)
common.py:110:def handle_led_ctrl(roarm_type,command,command_data):
common.py:151:def handle_joints_radian_ctrl(roarm_type,command,command_data):    
common.py:271:            JsonCmd.LED_CTRL: handle_led_ctrl,
common.py:275:            JsonCmd.JOINTS_RADIAN_CTRL: handle_joints_radian_ctrl,
generate.py:50:        self.joints_radian_ctrl(radians=radians,speed=100,acc=0)
generate.py:53:    def led_ctrl(self, led):
generate.py:84:    def feedback_get(self):
generate.py:102:    def joints_radian_ctrl(self, radians, speed, acc):
generate.py:117:        value = self.feedback_get()
generate.py:151:        value = self.feedback_get()
generate.py:210:        value = self.feedback_get()
generate.py:224:        value =  self.feedback_get()
generate.py:242:        value =  self.feedback_get() 
[exit=0]
[7.1]
__init__.py:3:from __future__ import absolute_import
__init__.py:4:import datetime
__init__.py:5:from roarm_sdk.roarm import roarm
__init__.py:6:from roarm_sdk.generate import CommandGenerator
__init__.py:7:from roarm_sdk import utils
roarm.py:3:from __future__ import division
roarm.py:4:import time
roarm.py:5:import threading
roarm.py:6:import serial
roarm.py:7:import requests
roarm.py:8:import json
roarm.py:10:from roarm_sdk.generate import CommandGenerator
roarm.py:11:from roarm_sdk.common import JsonCmd, write, read
roarm.py:12:from roarm_sdk.utils import calibration_parameters
common.py:3:from __future__ import division
common.py:4:import time
common.py:5:import json
common.py:6:import queue
common.py:7:import threading
common.py:8:import logging
common.py:9:import math
common.py:10:from datetime import datetime
generate.py:3:import sys
generate.py:4:import logging
generate.py:5:import time
generate.py:6:import math
generate.py:8:from roarm_sdk.logger import setup_logging
generate.py:9:from roarm_sdk.utils import calibration_parameters
generate.py:10:from roarm_sdk.common import JsonCmd, DataProcessor
logger.py:2:import logging
logger.py:3:import logging.handlers
[exit=0]
```

**静态检查已验证**。七组八条命令成功。SDK-005 的类与方法索引见 05 组。

- `roarm.py:15` 声明 `class roarm(CommandGenerator)`。第 19–47 行初始化父类、校准参数与状态，按选项创建线程锁。指定 host 时保存 host，否则配置并打开串口。
- `__init__.py:4–21` 在包初始化时加载子模块、重新导出名称，并求值 `datetime.datetime.now().year`。两个完整文件的顶层代码未见直接打开串口或发送 HTTP。通信调用位于方法体。其余四个文件只看过行数与匹配行，传递导入的全部副作用仍未验证。
- `generate.py:102` 定义 joints_radian_ctrl，`generate.py:84` 定义 feedback_get，`generate.py:53` 定义 led_ctrl。它们通过 CommandGenerator 继承进入 roarm 类。`common.py:110,151` 匹配到两个相关处理函数。
- 内部依赖来自导入匹配：__init__ → roarm、generate、utils；roarm → generate、common、utils；generate → logger、utils、common。common、logger 的匹配行均为标准库导入，utils 没有匹配行。
- 前六条驱动 import 已验证，第七条的运行时导入仍未验证。pip 缓存警告根因尚未确定，权限未调整。

暂停在 **HUM-028.8.2.7.6**，等待 ChatGPT 分析。

## HUM-028.8.2.7.6 SDK 入口理论

已完成静态学习。roarm 继承 CommandGenerator（roarm.py:15）；host 为假值时构造器尝试打开串口（19–47）。SDK 支持串口和 HTTP（68–83）。generate.py:53、84、102 分别定义 LED、反馈和多关节弧度控制；roarm.py:52、68 分别定义 _mesg 和 _res。roarm.py:118–191 包含拖动示教、动作回放及 JSON 记录。硬件行为未验证。

## HUM-028.8.2.7.7 SDK 核心控制链路综合实验

2026-11-29。完整读取 SDK-002、003、004、006；SDK-001、005 沿用上一课记录。命令 01 至 03 如下。

```bash
cd ~/.local/lib/python3.10/site-packages/roarm_sdk
for file in common.py generate.py logger.py utils.py; do printf '\n[%s]\n' "$file"; cat -n -- "$file" || exit; done
grep -nE '^[[:space:]]*(class|def|async def)[[:space:]]' -- common.py generate.py logger.py utils.py
```

```text
[exit 1=0]

[common.py]
     1	# coding=utf-8
     2	
     3	from __future__ import division
     4	import time
     5	import json
     6	import queue
     7	import threading
     8	import logging
     9	import math
    10	from datetime import datetime
    11	
    12	class JsonCmd(object):
    13	    ECHO_SET = 605
    14	    MIDDLE_SET = 502
    15	    LED_CTRL = 114
    16	    TORQUE_SET = 210  
    17	    DYNAMIC_ADAPTATION_SET = 112     
    18	    FEEDBACK_GET = 105
    19	    JOINT_RADIAN_CTRL = 101    
    20	    JOINTS_RADIAN_CTRL = 102 
    21	    JOINT_ANGLE_CTRL = 121
    22	    JOINTS_ANGLE_CTRL = 122   
    23	    GRIPPER_MODE_SET = 222 
    24	    POSE_CTRL = 1041 
    25	    WIFI_ON_BOOT = 401    
    26	    AP_SET = 402
    27	    STA_SET = 403
    28	    APSTA_SET = 404   
    29	    WIFI_CONFIG_CREATE_BY_STATUS = 406 
    30	    WIFI_CONFIG_CREATE_BY_INPUT = 407     
    31	    WIFI_STOP =408
    32	                   
    33	class ReadLine:
    34	    def __init__(self, s):
    35	        self.buf = bytearray()  
    36	        self.s = s         
    37	        self.timeout = 0.1 
    38	        self.frame_start = b'{'
    39	        self.frame_end =  b"}\r\n"
    40	        self.max_frame_length = 512
    41	 
    42	    def readline(self):
    43	        start_time = time.time() 
    44	        while True:
    45	            i = max(1, min(self.max_frame_length, self.s.in_waiting))
    46	            data = self.s.read(i)
    47	            if data:
    48	                self.buf.extend(data)
    49	
    50	            end = self.buf.rfind(self.frame_end)
    51	
    52	            if end >= 0:  
    53	                start = self.buf.rfind(self.frame_start, 0, end)
    54	                if start >= 0 and start < end:
    55	                    r = self.buf[start:end + len(self.frame_end)] 
    56	                    self.buf = self.buf[end + len(self.frame_end):]
    57	                    return r
    58	                elif start == -1:
    59	                    continue
    60	
    61	            if time.time() - start_time > self.timeout:
    62	                break
    63	 
    64	    def clear_buffer(self):
    65	        self.buf = bytearray()
    66	        try:
    67	            self.s.reset_input_buffer()
    68	        except Exception as e:
    69	            print(f"Error resetting input buffer: {e}")
    70	        
    71	class BaseController:
    72	    def __init__(self, roarm_type, port):
    73	        self.log = logging.getLogger('BaseController')
    74	        self.ser = port
    75	        self.type = roarm_type
    76	        self.rl = ReadLine(self.ser)
    77	        self.data_buffer = None
    78	        
    79	        feedback_data_m2 = {"T": 1051, "x": 0, "y": 0, "z": 0, "b": 0, "s": 0, "e": 0, "t": 0, "torB": 0, "torS": 0, "torE": 0, "torH": 0}
    80	        feedback_data_m3 = {"T": 1051, "x": 0, "y": 0, "z": 0, "tit": 0, "b": 0, "s": 0, "e": 0, "t": 0, "r": 0, "g": 0, "tB": 0, "tS": 0, "tE": 0, "tT": 0, "tR": 0, "tG": 0}
    81	
    82	        switch_dict = {
    83	            "roarm_m2": feedback_data_m2,
    84	            "roarm_m3": feedback_data_m3,
    85	        }
    86	        self.base_data = switch_dict[self.type]
    87	        
    88	    def feedback_data(self):
    89	        try:
    90	            line = self.rl.readline().decode('utf-8')
    91	            self.data_buffer = json.loads(line)
    92	            self.base_data = self.data_buffer
    93	            self.rl.clear_buffer()   
    94	            return self.base_data                  
    95	        except json.JSONDecodeError as e:
    96	            self.log.error(f"JSON decode error: {e} with line: {line}")
    97	            self.rl.clear_buffer()
    98	        except Exception as e:
    99	            self.log.error(f"[base_ctrl.feedback_data] unexpected error: {e}")
   100	            self.rl.clear_buffer()
   101	    
   102	def handle_echo_or_torque_set(roarm_type,command,command_data):
   103	    command.update({"cmd": command_data[0]})
   104	    return command
   105	
   106	def handle_middle_set(roarm_type,command,command_data):
   107	    command.update({"id": command_data[0]})
   108	    return command
   109	    
   110	def handle_led_ctrl(roarm_type,command,command_data):
   111	    command.update({"led": command_data[0]})
   112	    return command
   113	
   114	def handle_m2_dynamic_adaptation(command,command_data):
   115	    command.update({"mode": command_data[0], "b": command_data[1],"s": command_data[2],"e": command_data[3],"h": command_data[4]})  
   116	    return command
   117	    
   118	def handle_m3_dynamic_adaptation(command,command_data):
   119	    command.update({"mode": command_data[0], "b": command_data[1],"s": command_data[2],"e": command_data[3],"t": command_data[4],"r": command_data[5],"h": command_data[6]})  
   120	    return command
   121	        
   122	def handle_dynamic_adaptation_set(roarm_type,command,command_data):
   123	    switch_dict = {
   124	        "roarm_m2": handle_m2_dynamic_adaptation,
   125	        "roarm_m3": handle_m3_dynamic_adaptation,
   126	    }
   127	    command = switch_dict[roarm_type](command,command_data)
   128	    return command
   129	            
   130	def handle_joint_radian_ctrl(roarm_type,command,command_data):
   131	    switch_dict = {
   132	        "roarm_m2": 4,
   133	        "roarm_m3": 6,
   134	    }
   135	    gripper = switch_dict[roarm_type]
   136	    if command_data[0] == gripper: 
   137	        command_data[1] = math.pi - command_data[1]        
   138	    command.update({"joint": command_data[0], "rad": command_data[1], "spd": command_data[2], "acc": command_data[3]})
   139	    return command
   140	    
   141	def handle_m2_joints_radian(command,command_data):
   142	    command_data[3] = math.pi - command_data[3]
   143	    command.update({"base": command_data[0], "shoulder": command_data[1], "elbow": command_data[2], "hand": command_data[3], "spd": command_data[4], "acc": command_data[5]})
   144	    return command
   145	    
   146	def handle_m3_joints_radian(command,command_data):
   147	    command_data[5] = math.pi - command_data[5]  
   148	    command.update({"base": command_data[0], "shoulder": command_data[1], "elbow": command_data[2], "wrist": command_data[3], "roll": command_data[4], "hand": command_data[5], "spd": command_data[6], "acc": command_data[7]})
   149	    return command
   150	        
   151	def handle_joints_radian_ctrl(roarm_type,command,command_data):    
   152	    switch_dict = {
   153	        "roarm_m2": handle_m2_joints_radian,
   154	        "roarm_m3": handle_m3_joints_radian,
   155	    }
   156	    command = switch_dict[roarm_type](command,command_data)
   157	    return command
   158	        
   159	def handle_joint_angle_ctrl(roarm_type,command,command_data):
   160	    switch_dict = {
   161	        "roarm_m2": 4,
   162	        "roarm_m3": 6,
   163	    }
   164	    gripper = switch_dict[roarm_type]
   165	    if command_data[0] == gripper: 
   166	        command_data[1] = 180 - command_data[1]  
   167	    command_data[2] = (command_data[2] * 180) / 2048
   168	    command_data[3] = (command_data[3] * 180) / (254*100)         
   169	    command.update({"joint": command_data[0], "angle": command_data[1], "spd": command_data[2], "acc": command_data[3]})
   170	    return command
   171	    
   172	def handle_m2_joints_angle(command,command_data):
   173	    command_data[3] = 180 - command_data[3]  
   174	    command_data[4] = (command_data[4] * 180) / 2048
   175	    command_data[5] = (command_data[5] * 180) / (254*100)
   176	    command.update({"b": command_data[0],"s": command_data[1],"e": command_data[2],"h": command_data[3], "spd": command_data[4], "acc": command_data[5]})  
   177	    return command
   178	    
   179	def handle_m3_joints_angle(command,command_data):
   180	    command_data[5] = 180 - command_data[5]
   181	    command_data[6] = (command_data[6] * 180) / 2048
   182	    command_data[7] = (command_data[7] * 180) / (254*100)   
   183	    command.update({"b": command_data[0],"s": command_data[1],"e": command_data[2],"t": command_data[3],"r": command_data[4],"h": command_data[5], "spd": command_data[6], "acc": command_data[7]})  
   184	    return command
   185	    
   186	def handle_joints_angle_ctrl(roarm_type,command,command_data):
   187	    switch_dict = {
   188	        "roarm_m2": handle_m2_joints_angle,
   189	        "roarm_m3": handle_m3_joints_angle,
   190	    }
   191	    command = switch_dict[roarm_type](command,command_data)
   192	    return command
   193	            
   194	def handle_gripper_mode_set(roarm_type,command,command_data):
   195	    command.update({"name": "boot", "step": f'{{"T":1,"mode":{command_data[0]}}}'})
   196	    return command
   197	
   198	def handle_m2_pose(command,command_data):
   199	    command_data[3] = math.pi - ((command_data[3] * math.pi) / 180)
   200	    command.update({"x": command_data[0], "y": command_data[1], "z": command_data[2], "t": command_data[3]})
   201	    return command
   202	    
   203	def handle_m3_pose(command,command_data):
   204	    command_data[3:5] = [(command_data * math.pi) / 180 for command_data in command_data[3:5]] 
   205	    command_data[5] = math.pi - ((command_data[5] * math.pi) / 180)
   206	    command.update({"x": command_data[0], "y": command_data[1], "z": command_data[2], "t": command_data[3], "r": command_data[4], "g": command_data[5]})
   207	    return command
   208	        
   209	def handle_pose_ctrl(roarm_type,command,command_data):
   210	    switch_dict = {
   211	        "roarm_m2": handle_m2_pose,
   212	        "roarm_m3": handle_m3_pose,
   213	    }
   214	    command = switch_dict[roarm_type](command,command_data)
   215	    return command
   216	    
   217	def handle_wifi_on_boot(roarm_type,command,command_data):
   218	    command.update({"mode":command_data[0]})
   219	    return command
   220	
   221	def handle_ap_or_sta_set(roarm_type,command,command_data):
   223	    return command
   224	    
   225	def handle_ap_sta_set(roarm_type,command,command_data):
   227	    return command
   228	
   229	def handle_m2_feedback(valid_data,data):
   230	    valid_data.append(data['b'])    
   231	    valid_data.append(data['s'])
   232	    valid_data.append(data['e']) 
   233	    data['t'] = math.pi - data['t'] 
   234	    valid_data.append(data['t'])
   235	#    valid_data.append(data['torB'])    
   236	#    valid_data.append(data['torS'])
   237	#    valid_data.append(data['torE'])
   238	#    valid_data.append(data['torH'])     
   239	    return valid_data
   240	
   241	def handle_m3_feedback(valid_data,data): 
   242	    valid_data.append(data['tit'])   
   243	    valid_data.append(data['b'])    
   244	    valid_data.append(data['s'])
   245	    valid_data.append(data['e'])  
   246	    valid_data.append(data['t'])
   247	    valid_data.append(data['r'])
   248	    data['g'] = math.pi - data['g']  
   249	    valid_data.append(data['g'])
   250	#    valid_data.append(data['tB'])    
   251	#    valid_data.append(data['tS'])
   252	#    valid_data.append(data['tE'])
   253	#    valid_data.append(data['tT'])
   254	#    valid_data.append(data['tR'])     
   255	    return valid_data
   256	                        
   257	class DataProcessor(object):
   258	    def _mesg(self, genre, *args):
   259	        """
   260	        Args:
   261	            genre: command type (Command)
   262	            *args: other data.
   263	                   It is converted to octal by default.
   264	                   If the data needs to be encapsulated into hexadecimal,
   265	                   the array is used to include them. (Data cannot be nested)
   266	        """
   267	        command_data = self._process_data_command(args)
   268	        switch_dict = {
   269	            JsonCmd.ECHO_SET: handle_echo_or_torque_set,
   270	            JsonCmd.MIDDLE_SET: handle_middle_set,
   271	            JsonCmd.LED_CTRL: handle_led_ctrl,
   272	            JsonCmd.TORQUE_SET: handle_echo_or_torque_set,
   273	            JsonCmd.DYNAMIC_ADAPTATION_SET: handle_dynamic_adaptation_set,
   274	            JsonCmd.JOINT_RADIAN_CTRL: handle_joint_radian_ctrl,
   275	            JsonCmd.JOINTS_RADIAN_CTRL: handle_joints_radian_ctrl,
   276	            JsonCmd.JOINT_ANGLE_CTRL: handle_joint_angle_ctrl,
   277	            JsonCmd.JOINTS_ANGLE_CTRL: handle_joints_angle_ctrl,
   278	            JsonCmd.GRIPPER_MODE_SET: handle_gripper_mode_set,
   279	            JsonCmd.POSE_CTRL: handle_pose_ctrl,
   280	            JsonCmd.WIFI_ON_BOOT: handle_wifi_on_boot,
   281	            JsonCmd.AP_SET: handle_ap_or_sta_set,
   282	            JsonCmd.STA_SET: handle_ap_or_sta_set,
   283	            JsonCmd.APSTA_SET: handle_ap_sta_set,
   284	            JsonCmd.WIFI_CONFIG_CREATE_BY_INPUT: handle_ap_sta_set
   285	        }
   286	
   287	        if genre:
   288	            command = {"T": genre}   
   289	                         
   290	        if command_data:
   291	            if genre in switch_dict:
   292	                command = switch_dict[genre](self.type,command,command_data) 
   293	                
   294	        elif not command_data:
   295	            command = command     
   296	                                   
   297	        real_command = self._flatten(command)
   298	        return real_command
   299	        
   300	    def _flatten(self, lst):
   301	        flat_list = json.dumps(lst) + "\n"
   302	        flat_list = flat_list.encode()
   303	        return flat_list
   304	        
   305	    def _process_data_command(self,args):
   306	        if not args:
   307	            return []
   308	        processed_args = []
   309	        for index in range(len(args)):
   310	            if isinstance(args[index], list):
   311	                processed_args.extend(args[index])
   312	            else:
   313	                processed_args.append(args[index])
   314	
   315	        return processed_args
   316	    
   317	    def _process_received(self, data, genre): 
   318	        if not data:
   319	            return None
   320	        print(data)  
   321	        switch_dict = {
   322	            "roarm_m2": handle_m2_feedback,
   323	            "roarm_m3": handle_m3_feedback
   324	        }                
   325	        res = []      
   326	        valid_data = []      
   327	        if genre == JsonCmd.FEEDBACK_GET:   
   328	            valid_data.append(data['x'])    
   329	            valid_data.append(data['y'])
   330	            valid_data.append(data['z'])             
   331	            if self.type in switch_dict:
   332	                valid_data = switch_dict[self.type](valid_data,data)                                   
   333	        else: 
   334	            valid_data = data  
   335	        res.append(valid_data)            
   336	        return res
   337	
   338	def write(self, command, method=None):
   339	    if method == "http":
   340	        log_command = ""
   341	        for i in command:
   342	            if isinstance(i, str):
   343	                log_command += i
   344	            else:
   345	                log_command += hex(i)[2:] + " "
   346	        # self.log.debug("_write: {}".format(log_command))
   347	
   348	        self.sock.sendall(command)
   349	    else:
   350	        self._serial_port.reset_input_buffer()
   351	        command_log = ""
   352	        for i in command:
   353	            if isinstance(i, str):
   354	                command_log += i[2:] + " "
   355	            else:
   356	                command_log += hex(i)[2:] + " "
   357	        #self.log.debug("_write: {}".format(command_log))
   358	        self._serial_port.write(command)
   359	        self._serial_port.flush()
   360	
   361	def read(self, genre):
   362	    if genre != JsonCmd.FEEDBACK_GET:
   363	        request_data = json.dumps({'T': 105}) + "\n"      
   364	        self._serial_port.write(request_data.encode())    
   365	
   366	    if self.base_controller is None:
   367	        self.base_controller = BaseController(port=self._serial_port, roarm_type=self.type)  
   368	
   369	    data = self.base_controller.feedback_data()
   370	    if data:
   371	        # self.log.debug("_read : {}".format(data))
   372	        return data
[generate.py]
     1	# coding=utf-8
     2	
     3	import sys
     4	import logging
     5	import time
     6	import math
     7	
     8	from roarm_sdk.logger import setup_logging
     9	from roarm_sdk.utils import calibration_parameters
    10	from roarm_sdk.common import JsonCmd, DataProcessor
    11	
    12	
    13	class CommandGenerator(DataProcessor):
    14	
    15	    def __init__(self, roarm_type=None, debug=False):
    16	        """
    17	        Args:
    18	            roarm_type : "roarm_m2" or "roarm_m3, type : str
    19	            debug : whether show debug info
    20	        """
    21	        self.type = roarm_type
    22	        self.debug = debug
    23	        setup_logging(self.debug)
    24	        self.log = logging.getLogger(__name__)
    25	        self.calibration_parameters = calibration_parameters
    26	                
    27	    def echo_set(self, cmd):
    28	        """Set echo 
    29	        Args:
    30	            cmd : [0,1], type : int
    31	            0 : disable echo
    32	            1  : enable echo
    33	        """
    34	        self.calibration_parameters(roarm_type=self.type, cmd=cmd)
    35	        return self._mesg(JsonCmd.ECHO_SET, cmd)
    36	    
    37	    def middle_set(self):
    38	        """Set current position to neutral calibration 
    39	        """
    40	        return self._mesg(JsonCmd.MIDDLE_SET, 254)
    41	                
    42	    def move_init(self):
    43	        """Move roarm to home position
    44	        """
    45	        switch_dict = {
    46	        "roarm_m2": [0, 0, 1.5708, 0],
    47	        "roarm_m3": [0, 0, 1.5708, 0, 0, 0],
    48	        }
    49	        radians = switch_dict[self.type]
    50	        self.joints_radian_ctrl(radians=radians,speed=100,acc=0)
    51	        return 1  
    52	
    53	    def led_ctrl(self, led):
    54	        """Ctrl led brightness
    55	        Args:
    56	            led : [0,255], type : int
    57	            0: darkest
    58	            255: brightest
    59	        """
    60	        self.calibration_parameters(roarm_type=self.type, led=led)
    61	        return self._mesg(JsonCmd.LED_CTRL, led)
    62	                 
    63	    def torque_set(self, cmd):
    64	        """Set torque
    65	        Args:
    66	            cmd : [0,1], type : int
    67	            0 : disable torque
    68	            1  : enable torque
    69	        """
    70	        self.calibration_parameters(roarm_type=self.type, cmd=cmd)        
    71	        return self._mesg(JsonCmd.TORQUE_SET, cmd)
    72	        
    73	    def dynamic_adaptation_set(self, mode, torques):
    74	        """Set dynamic adaptation
    75	        Args:
    76	            mode: [0,1], type : int
    77	            0: disable
    78	            1: enable
    79	            torque : [1,1000], type : list[int]
    80	        """
    81	        self.calibration_parameters(roarm_type=self.type, mode=mode, torques=torques)
    82	        return self._mesg(JsonCmd.DYNAMIC_ADAPTATION_SET, mode, torques)
    83	        
    84	    def feedback_get(self):
    85	        """Get feedback
    86	        Return:
    87	            list: a list of roarm feedback, type : List[float]
    88	        """
    89	        return self._mesg(JsonCmd.FEEDBACK_GET)
    90	
    91	    def joint_radian_ctrl(self, joint, radian, speed, acc):
    92	        """Send one radian of joint to robot arm
    93	        Args:
    94	            joint : id, type : int
    95	            radian : value, type : float
    96	            speed : [1,4096], type : int
    97	            acc : [1,254], type : int
    98	        """
    99	        self.calibration_parameters(roarm_type=self.type, joint=joint, radian=radian, speed=speed, acc=acc)
   100	        return self._mesg(JsonCmd.JOINT_RADIAN_CTRL, joint, radian, speed, acc)
   101	
   102	    def joints_radian_ctrl(self, radians, speed, acc):
   103	        """Send the radians of all joints to robot arm
   104	        Args:
   105	            radians: a list of radians, type : List[float]
   106	            speed : [1,4096], type : int
   107	            acc : [1,254], type : int
   108	        """
   109	        self.calibration_parameters(roarm_type=self.type, radians=radians, speed=speed, acc=acc)
   110	        return self._mesg(JsonCmd.JOINTS_RADIAN_CTRL, radians, speed, acc)
   111	        
   112	    def joints_radian_get(self):
   113	        """ Get the radian of all joints
   114	        Return:
   115	            list: a list of all radians, type : List[float]
   116	        """
   117	        value = self.feedback_get()
   118	        switch_dict = {
   119	            "roarm_m2": value[3:7],
   120	            "roarm_m3": value[4:10],
   121	        }
   122	        radians = switch_dict[self.type]
   123	        return radians
   124	
   125	    def joint_angle_ctrl(self, joint, angle, speed, acc):
   126	        """Send one angle of joint to robot arm
   127	        Args:
   128	            joint : id, type : int
   129	            angle : value, type : float
   130	            speed : [1,4096], type : int
   131	            acc : [1,254], type : int
   132	        """
   133	        self.calibration_parameters(roarm_type=self.type, joint=joint, angle=angle, speed=speed, acc=acc)
   134	        return self._mesg(JsonCmd.JOINT_ANGLE_CTRL, joint, angle, speed, acc)
   135	
   136	    def joints_angle_ctrl(self, angles, speed, acc):
   137	        """Send the angles of all joints to robot arm
   138	        Args:
   139	            angles: a list of angles, type : List[float]
   140	            speed : [1,4096], type : int
   141	            acc : [1,254], type : int
   142	        """
   143	        self.calibration_parameters(roarm_type=self.type, angles=angles, speed=speed, acc=acc)
   144	        return self._mesg(JsonCmd.JOINTS_ANGLE_CTRL, angles, speed, acc)
   145	
   146	    def joints_angle_get(self):
   147	        """ Get the angle of all joints
   148	        Return:
   149	            list: a list of all angles, type : List[float]
   150	        """
   151	        value = self.feedback_get()
   152	        switch_dict = {
   153	            "roarm_m2": value[3:7],
   154	            "roarm_m3": value[4:10],
   155	        }
   156	        radians = switch_dict[self.type]    
   157	        angles = [(radian * 180 / math.pi) for radian in radians]
   158	        return angles
   159	
   160	    def gripper_mode_set(self, mode):
   161	        """Set gripper mode        
   162	        Args:
   163	            mode : [0,1], type : int
   164	            0 : gripper
   165	            1 : wrist
   166	        """
   167	        self.calibration_parameters(roarm_type=self.type, mode=mode)
   168	        return self._mesg(JsonCmd.GRIPPER_MODE_SET, mode) 
   169	        
   170	    def gripper_radian_ctrl(self, radian, speed, acc):
   171	        """Set gripper radian
   172	        Args:
   173	            radian: [0,1.57], type : float
   174	            speed: [1,4096], type : int
   175	            acc: [1,254], type : int
   176	        """
   177	        switch_dict = {
   178	            "roarm_m2": 4,
   179	            "roarm_m3": 6,
   180	        }
   181	        gripper = switch_dict[self.type]
   182	        self.joint_radian_ctrl(joint=gripper,radian=radian,speed=speed,acc=acc) 
   183	        return 1
   184	        
   185	    def gripper_angle_ctrl(self, angle, speed, acc):
   186	        """Set gripper angle
   187	        Args:
   188	            angle: [0,90], type : float
   189	            speed: [1,4096], type : int
   190	            acc: [1,254], type : int
   191	        """
   192	        switch_dict = {
   193	            "roarm_m2": 4,
   194	            "roarm_m3": 6,
   195	        }
   196	        gripper = switch_dict[self.type]        
   197	        self.joint_angle_ctrl(joint=gripper,angle=angle,speed=speed,acc=acc) 
   198	        return 1        
   199	                        
   200	    def gripper_radian_get(self):
   201	        """Get the radian of gripper
   202	        Return:
   203	            gripper radian, type : float
   204	        """
   205	        switch_dict = {
   206	            "roarm_m2": 6,
   207	            "roarm_m3": 9,
   208	        }
   209	        gripper = switch_dict[self.type]        
   210	        value = self.feedback_get()
   211	        radian = value[gripper]
   212	        return radian
   213	
   214	    def gripper_angle_get(self):
   215	        """Get the angle of gripper
   216	        Return:
   217	            gripper angle, type : float
   218	        """
   219	        switch_dict = {
   220	            "roarm_m2": 6,
   221	            "roarm_m3": 9,
   222	        }
   223	        gripper = switch_dict[self.type]                 
   224	        value =  self.feedback_get()
   225	        angle = (value[gripper]*180)/math.pi
   226	        return angle
   227	        
   228	    def pose_ctrl(self, pose):
   229	        """Ctrl pose
   230	        Args:
   231	            pose: a list of coords value, type : List[float]
   232	        """
   233	        self.calibration_parameters(roarm_type=self.type, pose=pose)
   234	        return self._mesg(JsonCmd.POSE_CTRL, pose)
   235	        
   236	    def pose_get(self):
   237	        """Get the pose from robot arm, coordinate system based on base
   238	        Return:
   239	            list : a list of coords value, type : List[float] 
   240	        """  
   241	        poses = []               
   242	        value =  self.feedback_get() 
   243	        value.extend([0] * (20 - len(value)))       
   244	        switch_dict = {
   245	            "roarm_m2": value[0:3] + [value[6]],
   246	            "roarm_m3": value[0:4] + [value[8], value[9]],
   247	        }      
   248	        poses = switch_dict[self.type]                    
   249	        poses[3:] = [(pose * 180 / math.pi) for pose in poses[3:]] 
   250	        return poses
   251	        
   252	    def wifi_on_boot(self, wifi_cmd):
   253	        """Set wifi mode        
   254	        Args:
   255	            wifi_cmd : [0,3], type : int
   256	            0 : WIFI close
   257	            1 : AP model
   258	            2 : STA model
   259	            3 : AP + STA model
   260	        """
   261	        self.calibration_parameters(roarm_type=self.type, wifi_cmd=wifi_cmd)
   262	        return self._mesg(JsonCmd.WIFI_ON_BOOT, wifi_cmd) 
   263	
   265	        """Set ap
   266	        Args:
   269	        """
   272	
   274	        """Set sta
   275	        Args:
   278	        """
   281	
   283	        """Set ap + sta
   284	        Args:
   289	        """
   293	
   294	    def wifi_config_creat_by_status(self):
   295	        """Save wifi config by status
   296	        """
   297	        return self._mesg(JsonCmd.WIFI_CONFIG_CREATE_BY_STATUS)   
   298	        
   300	        """Save wifi config by input
   301	        Args:
   306	        """
   310	                        
   311	    def wifi_stop(self):
   312	        """Stop wifi
   313	        """
   314	        return self._mesg(JsonCmd.WIFI_STOP)
   315	                
[logger.py]
     1	# coding=utf-8
     2	import logging
     3	import logging.handlers
     4	
     5	def setup_logging(debug=False):
     6	    root_logger = logging.getLogger()
     7	
     8	    debug_fomatter = logging.Formatter(
     9	        fmt="%(asctime)s.%(msecs)03d %(levelname).4s [%(name)s] %(message)s",
    10	        datefmt="%H:%M:%S",
    11	    )
    12	    logger_handle = logging.StreamHandler()
    13	    logger_handle.setFormatter(debug_fomatter)
    14	    if debug:
    15	        logger_handle.setLevel(logging.DEBUG)
    16	        save = logging.handlers.RotatingFileHandler(
    17	        "python_debug.log", maxBytes=100*1024*1024, backupCount=1)
    18	        save.setFormatter(debug_fomatter)
    19	        root_logger.addHandler(save)
    20	    else:
    21	        logger_handle.setLevel(logging.WARNING)
    22	
    23	    root_logger.addHandler(logger_handle)
    24	    root_logger.setLevel(0)

[utils.py]
     1	# coding=utf-8
     2	class RoarmDataException(Exception):
     3	    pass
     4	
     5	def check_value_type(param_type, value_type, _type):
     6	    if value_type is not _type:
     7	        raise RoarmDataException(
     8	            "The acceptable parameter {} should be an {}, but the received {}".format(param_type, _type, value_type))
     9	            
    10	def check_cmd_or_mode(param_type, value, range_data, value_type):
    11	    check_value_type(param_type, value_type, int)
    12	    if value not in range_data:
    13	        error = "The data supported by parameter {} is ".format(param_type)
    14	        lens = len(range_data)
    15	        for idx in range(lens):
    16	            error += str(range_data[idx])
    17	            if idx != lens - 1:
    18	                error += " or "
    19	        error += ", but the received value is {}".format(value)
    20	        raise RoarmDataException(error)
    21	
    22	def check_wifi_cmd(param_type, value, range_data, value_type):
    23	    check_value_type(param_type, value_type, int)
    24	    if value not in range_data:
    25	        error = "The data supported by parameter {} is ".format(param_type)
    26	        lens = len(range_data)
    27	        for idx in range(lens):
    28	            error += str(range_data[idx])
    29	            if idx != lens - 1:
    30	                error += " or "
    31	        error += ", but the received value is {}".format(value)
    32	        raise RoarmDataException(error)
    33	                
    34	def check_joint(value, valid_joints):
    35	    if value not in valid_joints:
    36	        raise RoarmDataException(
    37	            f"The id not right, should be in {valid_joints}, but received {value}"
    38	        )
    39	
    40	def check_joint_robot_limit(value, param_type, kwargs, roarm_type, param_name, robot_limit):
    41	    joint = kwargs.get('joint', None)
    42	    index = robot_limit[roarm_type]['joint'][joint - 1] - 1
    43	    limit_min = robot_limit[roarm_type][f"{param_type}_min"][index]
    44	    limit_max = robot_limit[roarm_type][f"{param_type}_max"][index]
    45	
    46	    if value < limit_min or value > limit_max:
    47	        raise RoarmDataException(f"{param_name} value not right, should be {limit_min} ~ {limit_max}, but received {value}")
    48	            
    49	def check_joints_robot_limit(values, param_type, roarm_type, robot_limit):
    50	    if not isinstance(values, list):
    51	        raise RoarmDataException(f"{param_type} must be a list.")
    52	    
    53	    values_len = len(robot_limit[roarm_type]["joint"])
    54	    if len(values) != values_len:
    55	        raise RoarmDataException("The length of {param_type} must be {values_len}.")
    56	    for index, value in enumerate(values):
    57	        limit_min = robot_limit[roarm_type][f"{param_type}_min"][index]
    58	        limit_max = robot_limit[roarm_type][f"{param_type}_max"][index]
    59	        if not limit_min <= value <= limit_max:
    60	            raise RoarmDataException(
    61	                f"Has invalid {param_type} value, error on index {index}. "
    62	                f"Received {value} but {param_type} should be {limit_min} ~ {limit_max}."
    63	            )
    64	                        
    65	def check_joint_speed_acc(param_type, value, valid_range, value_type):
    66	    check_value_type(param_type, value_type, int)
    67	    min_value, max_value = valid_range
    68	    if not min_value <= value <= max_value:
    69	        print(
    70	            f"{param_type} value not right, should be between {min_value} ~ {max_value}, "
    71	            f"but received {value}."
    72	        )   
    73	        if value < min_value:
    74	            value = min_value + 10
    75	        elif value > max_value:
    76	            value = max_value - 10
    77	                             
    78	def calibration_parameters(**kwargs):
    79	    robot_limit = {
    80	        "roarm_m2": {
    81	            "joint": [1, 2, 3, 4],            
    82	            "radians_min": [-3.3, -1.9, -1.2, -0.2],
    83	            "radians_max": [3.3, 1.9, 3.3, 1.9],            
    84	            "angles_min": [-190, -110, -70, -10],
    85	            "angles_max": [190, 110, 190, 100],
    86	            "positions_min": [-500, -500, 0, 0],
    87	            "positions_max": [500, 500, 600, 90],
    88	            "torques_min": [1, 1, 1, 1],
    89	            "torques_max": [1000, 1000, 1000, 1000],
    90	        },     
    91	        "roarm_m3": {
    92	            "joint": [1, 2, 3, 4, 5, 6],            
    93	            "radians_min": [-3.3, -1.9, -1.2, -1.9, -3.3, -0.2],
    94	            "radians_max": [3.3, 1.9, 3.3, 1.9, 3.3, 1.9],            
    95	            "angles_min": [-190, -110, -70, -110, -190, -10],
    96	            "angles_max": [190, 110, 190, 110, 190, 100],
    97	            "positions_min": [-500, -500, 0, -90,-180, 0],
    98	            "positions_max": [500, 500, 600, 90, 180, 90],
    99	            "torques_min": [1, 1, 1, 1, 1, 1],
   100	            "torques_max": [1000, 1000, 1000, 1000, 1000, 1000],
   101	        },          
   102	    }
   103	
   104	    parameter_validations = {
   105	        "cmd": lambda value, value_type, roarm_type, kwargs: check_cmd_or_mode("cmd", value, [0, 1], value_type),
   106	        "mode": lambda value, value_type, roarm_type, kwargs: check_cmd_or_mode("mode", value, [0, 1], value_type), 
   107	        "wifi_cmd": lambda value, value_type, roarm_type, kwargs: check_wifi_cmd("wifi_cmd", value, [0, 1, 2, 3], value_type),           
   108	        "joint": lambda value, value_type,  roarm_type, kwargs: check_joint(value, robot_limit[roarm_type]["joint"]),   
   109	        "radian": lambda value, value_type,  roarm_type, kwargs: check_joint_robot_limit(value, "radians", kwargs, roarm_type, "radian", robot_limit),
   110	        "angle": lambda value, value_type,  roarm_type, kwargs: check_joint_robot_limit(value, "angles", kwargs, roarm_type, "angle", robot_limit), 
   111	        "position": lambda value, value_type,  roarm_type, kwargs: check_joint_robot_limit(value, "positions", kwargs, roarm_type, "position", robot_limit),                
   112	        "radians": lambda value, value_type,  roarm_type, kwargs: check_joints_robot_limit(value, "radians", roarm_type, robot_limit),
   113	        "angles": lambda value, value_type,  roarm_type, kwargs: check_joints_robot_limit(value, "angles",  roarm_type, robot_limit),
   114	        "pose": lambda value, value_type,  roarm_type, kwargs: check_joints_robot_limit(value, "positions", roarm_type, robot_limit), 
   115	        "torques": lambda value, value_type,  roarm_type, kwargs: check_joints_robot_limit( value, "torques", roarm_type, robot_limit),       
   116	        "speed": lambda value, value_type,  roarm_type, kwargs: check_joint_speed_acc("speed", value, [0, 4096], value_type),
   117	        "acc": lambda value, value_type,  roarm_type, kwargs: check_joint_speed_acc("acc", value, [0, 254], value_type),
   120	    }
   121	
   122	    roarm_type = kwargs.get("roarm_type", None)
   123	    if roarm_type not in robot_limit:
   124	        raise RoarmDataException(f"Unknown roarm_type: {roarm_type}")
   125	
   126	    for parameter, value in kwargs.items():
   127	        if parameter == "roarm_type":
   128	            continue
   129	        
   130	        if parameter in parameter_validations:
   131	            try:
   132	                value_type = type(value)
   133	                parameter_validations[parameter](value, value_type, roarm_type, kwargs)
   134	            except RoarmDataException as e:
   135	                print(f"Error in parameter {parameter}: {str(e)}")
   136	                raise e  
   137	     
[exit 2=0]
common.py:12:class JsonCmd(object):
common.py:33:class ReadLine:
common.py:34:    def __init__(self, s):
common.py:42:    def readline(self):
common.py:64:    def clear_buffer(self):
common.py:71:class BaseController:
common.py:72:    def __init__(self, roarm_type, port):
common.py:88:    def feedback_data(self):
common.py:102:def handle_echo_or_torque_set(roarm_type,command,command_data):
common.py:106:def handle_middle_set(roarm_type,command,command_data):
common.py:110:def handle_led_ctrl(roarm_type,command,command_data):
common.py:114:def handle_m2_dynamic_adaptation(command,command_data):
common.py:118:def handle_m3_dynamic_adaptation(command,command_data):
common.py:122:def handle_dynamic_adaptation_set(roarm_type,command,command_data):
common.py:130:def handle_joint_radian_ctrl(roarm_type,command,command_data):
common.py:141:def handle_m2_joints_radian(command,command_data):
common.py:146:def handle_m3_joints_radian(command,command_data):
common.py:151:def handle_joints_radian_ctrl(roarm_type,command,command_data):    
common.py:159:def handle_joint_angle_ctrl(roarm_type,command,command_data):
common.py:172:def handle_m2_joints_angle(command,command_data):
common.py:179:def handle_m3_joints_angle(command,command_data):
common.py:186:def handle_joints_angle_ctrl(roarm_type,command,command_data):
common.py:194:def handle_gripper_mode_set(roarm_type,command,command_data):
common.py:198:def handle_m2_pose(command,command_data):
common.py:203:def handle_m3_pose(command,command_data):
common.py:209:def handle_pose_ctrl(roarm_type,command,command_data):
common.py:217:def handle_wifi_on_boot(roarm_type,command,command_data):
common.py:221:def handle_ap_or_sta_set(roarm_type,command,command_data):
common.py:225:def handle_ap_sta_set(roarm_type,command,command_data):
common.py:229:def handle_m2_feedback(valid_data,data):
common.py:241:def handle_m3_feedback(valid_data,data): 
common.py:257:class DataProcessor(object):
common.py:258:    def _mesg(self, genre, *args):
common.py:300:    def _flatten(self, lst):
common.py:305:    def _process_data_command(self,args):
common.py:317:    def _process_received(self, data, genre): 
common.py:338:def write(self, command, method=None):
common.py:361:def read(self, genre):
generate.py:13:class CommandGenerator(DataProcessor):
generate.py:15:    def __init__(self, roarm_type=None, debug=False):
generate.py:27:    def echo_set(self, cmd):
generate.py:37:    def middle_set(self):
generate.py:42:    def move_init(self):
generate.py:53:    def led_ctrl(self, led):
generate.py:63:    def torque_set(self, cmd):
generate.py:73:    def dynamic_adaptation_set(self, mode, torques):
generate.py:84:    def feedback_get(self):
generate.py:91:    def joint_radian_ctrl(self, joint, radian, speed, acc):
generate.py:102:    def joints_radian_ctrl(self, radians, speed, acc):
generate.py:112:    def joints_radian_get(self):
generate.py:125:    def joint_angle_ctrl(self, joint, angle, speed, acc):
generate.py:136:    def joints_angle_ctrl(self, angles, speed, acc):
generate.py:146:    def joints_angle_get(self):
generate.py:160:    def gripper_mode_set(self, mode):
generate.py:170:    def gripper_radian_ctrl(self, radian, speed, acc):
generate.py:185:    def gripper_angle_ctrl(self, angle, speed, acc):
generate.py:200:    def gripper_radian_get(self):
generate.py:214:    def gripper_angle_get(self):
generate.py:228:    def pose_ctrl(self, pose):
generate.py:236:    def pose_get(self):
generate.py:252:    def wifi_on_boot(self, wifi_cmd):
generate.py:294:    def wifi_config_creat_by_status(self):
generate.py:311:    def wifi_stop(self):
logger.py:5:def setup_logging(debug=False):
utils.py:2:class RoarmDataException(Exception):
utils.py:5:def check_value_type(param_type, value_type, _type):
utils.py:10:def check_cmd_or_mode(param_type, value, range_data, value_type):
utils.py:22:def check_wifi_cmd(param_type, value, range_data, value_type):
utils.py:34:def check_joint(value, valid_joints):
utils.py:40:def check_joint_robot_limit(value, param_type, kwargs, roarm_type, param_name, robot_limit):
utils.py:49:def check_joints_robot_limit(values, param_type, roarm_type, robot_limit):
utils.py:65:def check_joint_speed_acc(param_type, value, valid_range, value_type):
utils.py:78:def calibration_parameters(**kwargs):
[exit 3=0]
```

- 多关节控制：generate.py:102–110 验证参数并调用 _mesg，common.py:20、141–157、257–315 形成 T=102 和 spd/acc。M3 按 base、shoulder、elbow、wrist、roll、hand 顺序，M2 只有 base、shoulder、elbow、hand。两型均把 hand 转为 π−hand。JSON 加 LF 后编码，由 roarm.py:52–83 走 HTTP 或串口，串口写入见 common.py:338–359。
- 反馈：generate.py:84–89 和 common.py:18、287–303 生成仅含 T=105 的请求。HTTP 路径解析响应文本，串口路径先写再读，common.py:361–372、88–100、42–62 接收并解析 JSON 帧。common.py:229–255、317–336 构造 M2 [x,y,z,b,s,e,π−t] 或 M3 [x,y,z,tit,b,s,e,t,r,π−g]，roarm.py:91–95 解包。默认字典的 T=1051 和扭矩字段未进入结果列表。generate.py:112–123、236–250 表明关节切片按弧度使用，x/y/z 与原始扭矩的单位待验证。
- LED：generate.py:53–61 调用 _mesg，common.py:15、110–112、271、287–303 封装 T=114 与 led，再走同一发送路径。文档写整数 0–255，utils.py:104–136 校验表没有 led。
- utils.py:49–63、79–101、112 检查 list 类型、型号对应关节数及各关节弧度闭区间。固件限位未验证。generate.py:105–107 将 speed/acc 的文档范围写作 1–4096 和 1–254；utils.py:116–117 的校验区间从 0 开始。utils.py:65–76 要求严格 int，超范围只打印并重绑局部值，无返回修正，原整数仍进入打包。物理单位与固件实际限制待验证。
- roarm.py:19、37–47 默认 115200 baud，串口读 timeout 0.1 s。common.py:37–62 另有 0.1 s 帧搜索计时，起止为左花括号和右花括号加 CRLF，512 限制单次读取大小。同步 read 可延后检查，缺起始符的 continue 会跳过本轮超时判断。roarm.py:73 的 HTTP 请求未显式设 timeout。
- roarm.py:62–66 默认用实例锁包围 _res 中的通信及重试，打包先于取锁。68–95 最多十轮，None 或空字节才继续，耗尽返回 -1；非反馈使用请求字节作为返回依据，设备确认未验证。HTTP 和解析异常未在 _res 捕获。common.py:88–100 捕获串口反馈解析或其他错误，清缓冲并可隐式返回 None；发送异常和反馈缺键可向上传播。
- SDK 自有顶层执行包括导入、声明及 SDK-001 求取年份，未见直接打开串口或发送 HTTP。generate.py:15–25 和 logger.py:5–24 的日志配置在构造路径上，debug 时可创建日志；roarm.py:47 的串口打开也在构造器内。串口与网络受阻断、禁止实例化的隔离环境，是下一阶段仅导入检查可考虑的条件。传递依赖的实际导入副作用尚未验证。

已验证静态源码和三条链路，运行行为未验证。当前暂停在 HUM-028.8.2.7.8。

HUM-028.8.2.7.7-04 以 `python3 -` 运行档案读回检查，用 `ast.parse` 静态解析文本并核对声明。共逐行比对 848 个带行号源码行，核对 77 项新增声明（38、29、1、9）。common.py 与 generate.py 的最后一行无换行符，故带行号计数各比旧 `wc -l` 多一。四份档案读回通过。Git 状态与实验前一致，`src/` 相对 HEAD 无受跟踪差异。

## HUM-028.8.2.7.8 SDK 静态综合结论

已完成静态归档。六个文件均完成静态读取，共 1066 个显示行（22 + 372 + 315 + 24 + 196 + 137）。三条链路为 T=102 多关节控制、T=105 反馈、T=114 LED，均完成静态分析。实际 SDK 导入和硬件行为尚未验证。VLA-R01 至 VLA-R07 见[安全档案](../../vla_project/SAFETY.md)。

## VLA-001 项目初始化

2026-11-29 建立 VLA-15D 项目档案并进行只读盘点，见[项目实验](../../vla_project/EXPERIMENTS.md)。兼容性验证待 VLA-002。

## GH-008.6 GitHub CLI 接入验证

日期 2026-11-29。目标为读取 CLI 版本、认证状态及三个公开仓库的基础元数据。命令见 [命令档案](COMMANDS.md#gh-0086-github-cli-只读验证命令)。

- `gh --version` 输出 2.4.0+dfsg1，退出 0。
- 三条仓库查询默认沙箱均报告无法连接 api.github.com，分别退出 1。独立申请只读 API 权限后，三条均退出 0。

| 仓库 | 公开 | 默认分支 |
| --- | --- | --- |
| waveshareteam/roarm_ws | 是 | ros2-humble |
| waveshareteam/lerobot | 是 | main |
| huggingface/lerobot | 是 | main |

验证状态为**已验证**，范围为认证状态与仓库元数据。下一步回到 VLA-003。

## GH-008.7 安全规则归档

经用户授权，将 GitHub CLI 查询、远程修改审批、禁止上传和凭据保护、远程与本地源码核验规则写入 AGENTS.md 第 6 章及权限档案。原有历史编号、CP-001 与硬件安全规则保留。

## SBX-005 与 SBX-007 · 2026-11-30

目的为验收项目长期权限并记录可恢复配置。命令与参数见 [COMMANDS](COMMANDS.md#sbx-005--2026-11-30)，编号与来源见 PERMISSIONS *(not in this snapshot)*，sudo 错误见 [ERRORS](ERRORS.md#sbx-005--2026-11-30)。

实际输出为五个 HTTP 200、ENV-002 临时写入与清理成功、构建工具升级退出 0、29 项测试通过（包括真实 127.0.0.1 回环）。FFmpeg 已从 Ubuntu 软件包数据库和 CLI 验证。涉及 ENV-002、系统 FFmpeg、AGENTS.md、学习档案与 VLA 项目档案。权限验收已验证，归档已完成。后续使用项目级独立 FFmpeg 验证官方 SVT-AV1 数据集写入。

## VID-001–VID-007、VLA-DEV-002.9、VLA-DEV-003 · 2026-11-30

VID-001 至 VID-006 来自用户独立终端，不作为 Codex 执行记录。VID-007 主用、备用、系统与自动回退已实测。VLA-DEV-002.9 测试覆盖六维、十二维、固定 FPS 和连续帧，已验证。VLA-DEV-003 本地可执行准备已验收，真实权重、门控缓存和 GPU 仍待验证。命令、实际结果、问题及下一步见 [项目实验](../../vla_project/EXPERIMENTS.md)。

## VLA-DEV-003.8–005 · 2026-11-30

固定权重公开清单及磁盘预检通过，真实下载未开始。离线双语验证入口及合成回归通过，用户 gated 缓存待准备。L40S/4090 公开价格与单臂到货计划已归档。实际命令、退出码、验收与后续见 [VLA 项目实验](../../vla_project/EXPERIMENTS.md)。

## MAN-001–006 与 VLA-DEV-006

MAN 用户证据与独立 SDK/磁盘状态见 权限档案 *(not in this snapshot)*。最终综合 40/40 通过，0 失败，0 跳过。命令、范围、环境与问题见 [项目实验](../../vla_project/EXPERIMENTS.md)。合成/模拟覆盖不代表真实模型、云端或硬件通过。


VLA-DEV-007 建立第二阶段编号，历史 VID、002.9、003、004、005、006 保留。现场权限和证据划分见 [项目实验](../../vla_project/EXPERIMENTS.md)。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）


003.9 已验证，真实双语与缓存恢复专项 2 次通过，工程回归 50/50。详见 [项目实验](../../vla_project/EXPERIMENTS.md)。

VLA-L01 学习中。VLA-L01-EXP02.1–EXP02.6 由用户在独立 Ubuntu 终端验证通过。VLA-L01-EXP03.1 暂停，尚未读取 app/__init__.py。VLA-L01-EXP03.2 尚未读取 app/__main__.py。课后测试及交互实验待确认。

## VLA-L01 · Fast Track 学习归档（2026-11-30）

- VLA-L01-EXP03.1 已验证。用户独立终端读取 `app/__init__.py` 并通过。
- VLA-L01-EXP03.2 已验证。用户独立终端读取 `app/__main__.py`，共 75 行，通过。
- VLA-L01.16、VLA-L01.17.1–17.5 已讲解。
- 理论暂停于 VLA-L01.17.6，`app/__main__.py` 第 28 行 `with ExitStack() as stack:`。知识测试尚未提交成绩。本轮不续课。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

004.1 已验证的实例和 SSH 证据来自用户报告。004.2.1 传输包准备及本地恢复验证通过，004.2.2 CUDA/BF16 与 004.2.3 真实 π0 待执行。详见 [项目实验](../../vla_project/EXPERIMENTS.md)。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-001–008 · 当前 Vast.ai 实例 00000000

USER_VERIFIED：SSH-001 Linux SSH/SCP/rsync 路径为 /usr/bin/ssh、/usr/bin/scp、/usr/bin/rsync；SSH-002 Windows SSH 为 /mnt/c/Windows/System32/OpenSSH/ssh.exe，OpenSSH_for_Windows_9.5p2 / LibreSSL 3.8.2；SSH-003 WSL 调用 Windows SSH 成功；SSH-004 首次 BatchMode 报 Permission denied (publickey)，失败保留。005.1 普通 PowerShell 设置服务 PermissionDenied，管理员 PowerShell 启动服务成功；005.2 加载专用 ED25519；005.3 已启用主机校验的 BatchMode 返回 145ee96f7f29 / root / /root，退出 0。008.1 用户执行 Automatic 成功。MAN-008.6/7 用户实测 RTX 4090 / 49140 MiB / 1 MiB / 33°C / 0% / 595.104.02、Ubuntu 22.04.5、Python 3.10.19、Toolkit 12.6.85、90 GB。cgroup 225777287168 B 和 nproc 256 为环境可见值，无独占分配证据。

CODEX_VERIFIED：SSH-006 首次沙箱退出 1，按审批重试退出 0。SSH-007 A 包 24741 B 双向 SCP 与远端 hash 均通过，cmp 退出 0。SSH-008.1 已核实 Auto/Running 和专用身份已加载；008.2 别名当前登录成功。008.3–.6 快速检查及档案见 QUICK_START。008.7 PENDING_REBOOT_VERIFICATION。原始命令要点、输出和耗时见 vla_project/outputs/VLA-DEV-004.2/SSH-007/ssh-evidence.txt。正式 CUDA 和模型阶段未运行。

## VLA-DEV-004.2.1 · 新预算预检结果（2026-11-30）

新累计上限为 6 h、GPU $10、总额 $15，限继续 00000000。CODEX_VERIFIED：Windows BatchMode SSH 在线，远端 A 24741 B 与哈希匹配，退出 0（4.05 秒）。PowerShell 仅查配置文件与该项目备份文件名，退出 0，配置存在、匹配备份 0。A/D 本地哈希与 A 的 SSH-007 回传对照通过。证据见 vla_project/outputs/VLA-DEV-004.2/budget-preflight/004.2.1.txt。缺少累计时长、费率与最新账单，部署 BLOCKED。已请求用户核实，并在不能立即核账时先停机保留。当前 Inactive 未确认。

## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

按用户当轮指示跳过等待控制台数据，复用在线 00000000；6 h/$10/$15 上限未调整，实际账单未核实。FAST-001：A 解包、B 干净固定 worktree、D 校验及恢复、独立 Python 3.10.12 venv、68 B 持久化标记完成。FAST-002：固定依赖安装、pip check、CUDA 实算 14、同步后 BF16 矩阵全部 16、FFmpeg/libsvtav1、π0 导入和离线 Tokenizer 已通过。FAST-003：Windows SCP 实测约 0.368 MB/s，按采样估计尚需约 10.55 h，超过累计 6 h 上限。已停止对应 Windows SCP，保留 82378752 B 部分文件。FAST-004 未执行。FAST-005 环境证据和依赖锁回传、SHA256 校验与恢复通过，已请用户控制台 Stop 并保留磁盘，Inactive 待确认。证据见 outputs/VLA-DEV-004.2/fast-20261130/。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

现有 00000000 环境恢复通过。16 MiB 云端测速退出 0，HTTP 206、3.907 MB/s。固定权重经 SDK 匿名下载 202.44 s，69.18 MB/s，流式 SHA256 与固定哈希一致。真实 strict 一次加载 71.77 s，缺键/额外键均 0，实际共享参数一致。五轮 REAL_MODEL_INFERENCE 输出 float32 [1,50,32]、有限、各 10 次去噪。采样首轮 0.521 s、热轮中位 0.272 s。已回传并本地验证归档。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/。停机已请求，Inactive 待确认，累计账单待核。RoArm 实机和六维验收未执行，VLA-DEV-009 DEFERRED，理论继续暂停。

## DAY-01 收尾 · CLOSE-001–006

CLOSE-001–006 仅本地归档，原始证据与性能口径见 [项目结果](../../vla_project/RESULTS.md)。未发起新实验。

## GZ-FAST-002–007

002 = SW-001.9.5.5–.7，003 = SW-001.9.6，004 = SW-001.9.7–.8。005 MoveIt2，006 场景、相机与物理抓取，007 收尾。用户先行编号保留。独立实测及逐轮日志见 ~/gazebo_learning/roarm_m3_sim/records/EXPERIMENTS.md。

## GZ-FAST-008.1–.10

接触、参数对照、视觉接口和归档见独立工程 records/EXPERIMENTS.md。GZ-FAST-006 原证据保留。

## GZ-FAST-009.1–.12

A/B 两线实际状态与证据详见 ~/gazebo_learning/roarm_m3_sim/records/EXPERIMENTS.md。全量保持原编号和失败记录。

## VLA-DEV-011.1–.10

证据见 vla_project/outputs/VLA-DEV-011。π0 接口以标记的 CPU 替身验证，两路在途仿真目标的实际取消确认均通过。

## VLA-DEMO-001 · DEMO-D00

完成只读调查及证据校验。DEMO-D01–D08 均待讨论，当前暂无新增仿真实测。详见 [D00 记录](../../vla_project/demo/PROGRESS.md)。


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

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。 三轮 Mock 抓放与重置、GUI 取消及恢复、回归和失败证据按原实验证据存档。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261203/REPORT.md)。

## OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

用户反馈原文“我已经操作完了，非常完美。”已归档。最新独立运行 `official009-ui-run-RsD3qV` 核实 Plan Task → Check Safety → Start Task 及一轮成功抓放。第二轮、执行中 Stop Task 与 Reset Scene 缺少本次独立记录。 首轮 FK 抬升 30.010291 mm、撤离 30.010624 mm，采样最小净空 5.39405 mm，Action=4、MoveIt=1、home_ok=true。XY 偏差约 11.339 mm。

现行暂停点为 OFFICIAL-009-UI-001.8 · **EVIDENCE_INCOMPLETE / PAUSED_BY_USER**，等待用户下一步指令。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。XY 放置偏差、异常关停、DDS 权限隔离保持 OPEN。本次确认用户 RViz2 会话仍在运行，进程由用户保留。[独立验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-CLOSE/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。 四轮安全筛选净空均 5.39405 mm，抬升 30.007285–30.010291 mm、撤离 30.010624 mm，MTC=4/MoveIt=1、home_ok=true，放置终态无附着。最终取消与重置复验通过。[球体开发验收](../../vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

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

## OFFICIAL-011-FAST-TRACK-001 · 2026-12-04

规则解析接入已知双物体场景。运行 OFFICIAL-011 矩阵的最终状态为 0，域 98 图为空。
T01–T04 为场景独立抓放，T05、T06 各连续两轮。8 次抓放均有 Action、FK、候选净空、
无附着及非目标位置证据。另有正例 16、负例 20、专项控制检查 6。
索引 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/REPORT.md`。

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
