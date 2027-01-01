## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

[构建、导入表误判和安装前规则增量](WSL-INTEROP-FIX-003.md)均已定位并复验。普通沙箱的 WSL 互操作限制仍保留。

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

Scene B 蓝球曾在 move to place 与障碍物发生规划碰撞。蓝球、红圆柱和蓝圆柱也有附加净空拒绝。通过有限重规划、Scene B 专用布局和搜索余量解决。蓝圆柱、红球缩短最短逼近，实际碰撞和双重审计继续核对。

[专项报告及证据](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

原会话红圆柱三次 MTC 无解有 link5/OBJ-003 在途碰撞，另三次候选因 link5/OBJ-001 净空低于 2 mm 被拒绝。检测输出有独立断档。通过有界重新规划和无损 PNG 传输修复，保留真实失败记录与 450 ms 门限。MoveGroup/RViz 的关闭异常仍留档，ROS 图已清空。

[专项报告与证据](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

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

## 机制与故障记录

- **BUG-001**：底座与地面初始接触后出现早期超速。下移地面 2 mm 已通过空世界及两场景整机静止诊断，基座世界 Z=0.0701 m，漂移小于 1 nm。完整物理抓取验收仍未完成，保留诊断修正状态。
- **BUG-002**：控制器接管位置跳变。F 组在 JTC 激活邻近的 1 ms 间隔出现 J3 −13.3886 rad/s 位置差分，而该样本原生 J3 速度字段约 +0.0484 rad/s。源码链为 read → 已活动控制器 update → manager 切模式和激活 → GazeboSystem write。JTC 激活可选择状态并排入 hold，但要等其后续 update 写入位置命令。旧命令在这一间隙仍可被消费。项目 SeededJTC 激活前写入当前值，通过启动/低幅验收，解除 001.4.3-R 接管阻塞。官方首条硬件写入时刻仍未直接观察。
- 三次独立冷启动各 5 仿真秒验收通过，另在新冷启动完成低幅 J6 +0.015 rad。Action 状态 4，误差约 0.0000503 rad。第二目标 +0.025 rad 发出后取消，回执接受、终态 5，随后观测 0.8 仿真秒，旧目标无继续执行。
- Scene-001/002 30 mm 平面双球，采用原固定基座与 2 mm 地面修正，各通过 5 秒稳态、桌面碰撞正对照与静止球心检查。台面尺寸、球初始状态和基座坐标未随地面改变，原始和当前场景参数已保存。
- 精确版本、函数、行号见 PHASE-02-RECOVERY-002/SOURCE_AUDIT.md。六轴、ROS2 参考、接口归属、启动日志和物理试次见 timeline.jsonl 与逐组证据。此轮均为 DIAGNOSTIC_ONLY。

[恢复点](../../vla_project/demo/NEXT_TASK.md) · [故障与实验](../../vla_project/demo/EXPERIMENTS.md)

# 错误记录

## 用途

记录错误现象、原因、解决过程和复验依据。

## 记录模板

- 错误编号
- 日期与关联实验
- 触发步骤
- 错误原文
- 原因与依据
- 解决过程
- 复验命令与实际结果
- 验证状态

## MIG-001 WSL2 与 Ubuntu 历史档案

来源为用户此前的 ChatGPT 学习记录，时间范围为 2026 年 11 月 28 日及此前。本次 Codex 仅迁移档案，未重新执行历史操作。“已验证（历史）”表示用户提供的历史记录中已有对应结果。

### Ubuntu 24.04 下载中断

- 原始错误编号与关联实验编号均待补充。
- 触发步骤为下载 Ubuntu 24.04。历史错误原文为 `WININET_E_CONNECTION_RESET`，下载进度曾停留在 33.8% 和 9.2%。
- 根因**未验证**。现有资料未提供具体重试或修复过程。
- 后续安装成功，安装结果为**已验证（历史）**。

## ROS2 历史错误证据缺口

已恢复的错误和警告见下节。尚未找回的原输出及修复细节按 [实验批次](EXPERIMENTS.md#批次记录) 保留待补充。

## AI-001.8.2.1 历史错误与警告补录

下列验证状态来自恢复的历史记录。无原编号处待补充。

| 原编号 / 批次 | 现象与处理 | 历史验证状态 |
| --- | --- | --- |
| 编号待补充 / MIG-004 | PyNaCl 缺少 cffi。修复后 `pip check` 输出 `No broken requirements found`。修复命令待补充 | 依赖检查已验证 |
| 编号待补充 / MIG-004 | rosdep install 找不到 ros-humble-warehouse-ros-mongo，apt-cache search 确认 warehouse_ros 和 warehouse_ros_sqlite 可用。改用 SQLite，见实验记录 | 系统依赖检查已验证，数据库运行时未验证 |
| HUM-023-E01 | moveit_task_constructor_core 编译 merge.cpp.o 时出现 `cc1plus Killed` | HUM-023.7.1 用 `sudo dmesg -T \| grep -Ei 'oom\|out of memory\|killed process' \| tail -20` 以可读时间筛查末尾 OOM 日志，确认 global_oom 终止 cc1plus。HUM-023.7.2 用 `export CMAKE_BUILD_PARALLEL_LEVEL=1` 和 `export MAKEFLAGS="-j1"` 限制并行，399 秒编译成功。HUM-023.7.3 扩大 WSL 内存与 Swap 的备用方案未执行 |
| HUM-023-W01 | roarm_moveit_cmd 编译成功。solver.hpp 中 ARM_L3_LENGTH_MM_A_0：280.15 → 144.49、ARM_L3_LENGTH_MM_B_0：1.73 → 0、ARM_L4_LENGTH_MM_A：67.85 → 171.67、ARM_L4_LENGTH_MM_B：5.98 → 13.69 的宏重复定义，另有 EEMode 布尔窄化及 MoveItErrorCode 弃用警告 | 可能涉及 M2/M3 几何参数，实际影响未验证，未记录修复 |
| HUM-023-W02 | roarm_moveit_mtc_demo 构建成功，pick_place_parameters.hpp 旧包含路径弃用 | 未改源码 |
| HUM-028-E01 | `ros2 topic echo /tf_static --qos-durability transient_local --once` 等待，Ctrl+C 结束。HUM-028.6.6.2.1 明确加入 reliable 后读到数据 | 成功方案已验证，首次等待根因未验证 |
| HUM-R-E01 | 重启环境后节点发现不一致。用 `ros2 node list --no-daemon --spin-time 5` 跳过 daemon 并等待发现，随后重启 daemon 后恢复 | 恢复有历史记录，根因未确认 |
| HUM-028-E02 | rqt_graph 未显示测试订阅者，重启订阅端并刷新后恢复 | 历史恢复已记录 |
| HUM-028-E03 | Joint State Publisher GUI 曾消失，后续正常 | 根因及实际恢复动作未完整确认 |
| AI-001-W01 | Codex 提示 PATH 中找不到 bubblewrap。AI-001.6.3.1 检查未安装。AI-001.6.3.2 历史 `sudo apt install bubblewrap` 成功。AI-001.6.3.3 核验 `/usr/bin/bwrap`、0.6.1、Debian 包 0.6.1-1ubuntu0.3 | 安装和版本已验证。AI-001.6.3.4 独立功能测试已跳过。AI-001.6.3.5 警告是否彻底消失未验证 |

## HUM-028.8.2.6.2 RD-006 静态风险

以下均为静态分析，运行时**未验证**。

- RD-006-R01 环境变量缺失风险。第 16 行直接读取 ROARM_MODEL。
- RD-006-R02 SDK 初始化异常处理风险。第 17 行构造调用无本地异常处理。
- RD-006-R03 关节名称缺失风险。第 23–26、32–37 行依赖 name.index。
- RD-006-R04 position 长度不足风险。第 23–26、32–37 行按名称索引读取数组。
- RD-006-R05 不支持的机械臂型号风险。第 57–61 行直接索引型号映射。
- RD-006-R06 速度和加速度参数固定。见第 64 行。
- RD-006-R07 未使用 feedback_get 返回值。见第 65 行。
- RD-006-R08 LED 控制未显式捕获串口异常。见第 69–71 行。
- RD-006-R09 main 未显式使用 try-finally 清理。见第 73–78 行。
- RD-006-R10 本文件未显式检查关节角度限制。见第 42–67 行。

### HUM-028.8.2.7.1 pip 缓存提示

pip 报告其缓存目录或父目录所有者不符或不可写，已禁用缓存。两项元数据正常输出，退出 0。具体权限状况未复验。

## SBX-005 · 2026-11-30


后续 `dpkg-query` 确认 FFmpeg 已安装（7:4.4.2-0ubuntu0.22.04.1）。系统构建提供 libaom-av1，项目的官方 libsvtav1 路径使用独立构建。

## VID-007 与 VLA-DEV-003 · 2026-11-30

BtbN 复现 preset 10 画质警告。官方生产时间戳路径已修复。匿名 tokenizer HEAD HTTP 401，CUDA/NVML 未在当前沙箱通过。错误、处理与复验见 [项目错误档案](../../vla_project/ERRORS.md)。

## VLA-DEV-003.8–003.9 · 2026-11-30

真实 verify-only 和 tokenizer 检查各退出 2，分别缺大型权重和经授权的 PaliGemma 缓存。合成回归与公开元数据通过，真实前置条件待用户授权或操作。见 [项目错误](../../vla_project/ERRORS.md)。

VLA-DEV-006 首次回归定位到时钟列表未追加，修复后 40 项通过。003.9 真实门控 HTTP 403 仅阻塞 tokenizer 和依赖其的完整运行，见 [项目错误](../../vla_project/ERRORS.md)。

003.8 首次下载后整文件 mmap 返回 ENOMEM。保留原文件，改读 header 和流式校验，独立复验已通过。

## GZ-FAST · 实测故障

底座原始 Pose 全等断言改用实际位移和旋转容差。启动近关节限位通过既有 ready 初值缓解。RGB 640×480 吞吐低于目标，320×240 通过 15 仿真帧/秒。35 mm 和 20 mm 积木均未保持物理抬升，保留退出 3 的证据。

## GZ-FAST-008

原生 contacts 对照无可见 publisher。独立 ROS 传感器桌面正对照、两侧接触均实测。被动力矩变体反馈越界且 approach 超时。8 个可比较试验没有通过保持夹持。

## GZ-FAST-009

被动 J6 无力矩请求仍出现原生位置越界及 NaN 速度。首轮带桌面的 MOCK 被目标误差保护终止，隔离世界复验通过。早期回放有 shell 更新导致退出 2，最终新会话复验通过。

## VLA-DEV-011

首次回归发现录制快照未传递上下文，已修复后重验。空真实部署模板和训练输入的拒绝结果保留。


## DAY-CLOSE-20261203 · 收尾与暂停

保留 XY 偏差、关停异常、DDS 权限、阶段反馈、离散检测及 Mock 局限。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261203/KNOWN-ISSUES.md)。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。失败、中断与修复见收尾实验档案，原问题均保持 OPEN。[收尾总览](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](../../vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-011 · 2026-12-04

隔离构建路径、ROS BoundedVector 转换、初次 RViz 首帧等待和观察日志审计已修复。
最终验收会话关停时 MoveGroup 与 RViz2 均退出 -11，关闭后的 ROS 域 98 图为空。
仍保留 XY 放置偏差、超时、异常关停和 DDS 隔离遗留项。
详情 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/ERRORS.md`。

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
