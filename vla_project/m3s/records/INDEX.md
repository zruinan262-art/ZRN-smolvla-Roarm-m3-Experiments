# RoArm-M3-S 实机实验索引

## [M3S-SMOL-TRAIN-002.7-M2-002](M3S-SMOL-TRAIN-002.7-M2-002.md) · M2_002_BLOCKED_TORQUE_MOVEMENT_RISK

整臂路线，取消 J1 单独卸力。0.84 示例卸力前主动定位，恢复未排除旧目标突动。待机界面已显示，未开串口。核实实机版本、无动作卸力与恢复、断联复位、独立承托及防坠前禁止放行。以下为历史。

## [M3S-SMOL-TRAIN-002.7-M2-001](M3S-SMOL-TRAIN-002.7-M2-001.md) · M2_001_STANDBY_WAIT_ONSITE_AUTH

示教台待机，仅相机，记录锁定。离线检查已通过，真实拖动 0 次。下一步先确认全程防坠、停止、卸力和恢复扭矩方案，另获现场授权后才接入实机。以下为历史。

## M2-PREP-001 · 2026-12-18 · M2_PREP_001_WAIT_ONSITE_AND_NEW_AUTH

[M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001](M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001.md) 已通过，5.0002 Hz，25/25，最大 41.471 ms。COM4 已关闭，不得重开。中文相机预览独立保留。M2 离线软件准备和 25 组 LeRobot 观测回读通过，正式训练样本 0。等待空载现场确认和新授权，未卸力或拖动。以下为历史。

## [M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001](M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001.md) · CAMERA_CHANGED_USER_HOLD_BEFORE_OPEN

用户选择 3，暂不开口。相机路径已变，先核对相机和机位，等待用户解除暂停。开口及发送均 0，仅离线通过。以下为历史。

## MVP-DEV-001 · 2026-12-18 · MVP_DEV_001_OFFLINE_READY_NO_REOPEN

[5 Hz 初验准备](MVP-DEV-001.md)。5 秒 25 槽，≤100 ms 至少 23 组并核对实际连续性。历史两段均 22/25，仅模拟通过。COM4 已关闭，授权已用尽，CAM-001 关口后断流。下次需恢复相机并为新授权接入短测。未进入 M2。以下为历史记录。

## M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001 · 2026-12-18 12:29 KST

[最新记录](M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001.md) · RX07_FIX_001_PROBE_CE_OVERRUN_CLOSED_NO_BURST_NO_REOPEN。首查越限，已关口，连续阶段未启动。相机与中文报告保留，现场状态待复核。授权已用完，禁止重开或复用启动脚本。仅建议后续离线排查，不进入 M2。以下为历史记录。


## DAY-CLOSE-20261218-001 · 2026-12-18 KST · 已收尾，停止自动推进

[当日开发日志](../../daily_logs/2026-12-18.md) · [恢复入口](../../NEXT_TASK.md) · [关闭证据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/DAY-CLOSE-20261218-001/closure.json)。CAM-001、中文服务及 COM4 已关闭，物理断电待确认。暂停点 `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`。下一任务 `M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001`，修正后 10 Hz 仅离线通过。

## M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001 · 2026-12-18 00:33 KST · AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN

[串口故障修复及联合实测](M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001.md) · 完整 54/54 个 T1051，驱动无新增越限。有效连续应答 53/100，100 帧图像与六轴在 10/25/50 ms 内配对 14/45/53 组。未通过 10 Hz 验收。

## M3S-SMOL-TRAIN-002.7-M1-RX06-08 · 2026-12-18 00:11 KST · AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED

[一次主动查询与同步门槛检查](M3S-SMOL-TRAIN-002.7-M1-RX06-08.md) · RX06 因 CE_OVERRUN 失败，收到 4 × 64 B。RX07 和 RX08 已跳过。F 盘存储诊断表、原始片段密文及校验清单。

## M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 2026-12-17 23:53 KST · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[上电后被动接收实测](M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · COM4 已关闭，完整窗口，接收与发送均 0 B。100 帧相机数据独立回读通过，真实六轴和同步未验证，动作标签 0。

## M3S-SMOL-TRAIN-002.7-M1-RX05 · 2026-12-17 23:45 KST · BEFORE_ONSITE_POWER_AND_COM4

[上电静态观测准备](M3S-SMOL-TRAIN-002.7-M1-RX05.md) · 11 项接收测试、6 项浏览器验证及 10 秒离线并发演练通过。实机尚未开始。

## M3S-SMOL-TRAIN-002.7-M1-RX04 · 2026-12-17 23:31 KST · AFTER_RX04_CLOSED_NO_REOPEN

[被动接收与告警原文](M3S-SMOL-TRAIN-002.7-M1-RX04.md) · 29 B，12 号反馈失败，自动关闭。数据在 F 盘，未重连或发送指令。

## M3S-SMOL-TRAIN-002.7-M1-RX03 · 2026-12-17 23:25 KST

[单次被动接收](M3S-SMOL-TRAIN-002.7-M1-RX03.md) · 1 次打开，1 次关闭，0 条指令。CE_OVERRUN 提前停止，10 秒未完成。已封存实机记录和离线故障复现。

## M3S-SMOL-TRAIN-002.7-M1-RESUME-001 · 2026-12-17 23:17 KST

[WSL-INTEROP-FIX-003.1 / CAM-AUTO-START-001 / M1 联调](M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · 10 秒实拍 100 帧，重启和最终 ROI (560, 4, 1328, 1055) 已验证。暂停在打开 COM4 前。

## M3S-SMOL-TRAIN-002.7-M1 · 2026-12-17 22:10 KST · FAST-DEV-002 · PAUSED

[M1 被动接收](M3S-SMOL-TRAIN-002.7-M1.md) · 第一阶段 10 Hz，20 Hz 优化暂缓。RX01 身份检查未通过，RX02 未启动。用户已暂停实机，串口打开 0 次。

## M3S-SMOL-TRAIN-002.7-M1 · 2026-12-17 21:49 KST · STATIC_ONLY

[真实验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/验收报告.html) · [静态示教台](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/index.html) · [本轮状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/status.json) · [复位电路](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/checks/circuit.png)。用户仅授权静态通信和观测。21:40 用户报告主电源关，Type-C 已接。Windows 当前实例、服务和注册表匹配 COM4。10 Hz 回读 50/50 帧，20 Hz 回读 96/100 帧。新 Windows 入口 `F:\Robot_Experiments\M1-Static.cmd` 只枚举和采集 CAM-001，无串口打开。已独立核对两轮 296 帧。20 Hz 第二轮缺 4 个时段，硬件丢包率未知。上电前先通知用户。准入状态为 PAUSED_BEFORE_SERIAL_OPEN。未进入首次拖动。

**M3S-SMOL-TRAIN-002 · 2026-12-17 21:25 KST**　[统一验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/验收报告.html) · [电脑示教台](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/index.html) · [封存证据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/manifests/mock-20261217T113539Z/acceptance.json)。仅离线，未新增硬件实验。微雪串口录制会请求整臂卸力，本地 0.84 样例先执行 Move_to_location，实物固件、J6 独立保持与逐轴刷新均未验证。虚拟串口 20/10 Hz 分别完整收到 526/100 条。002.7-M1 停在实机接入前，下一步先准备空载静态检查。计划断电由用户手动操作。

**M3S-SMOL-TRAIN-001 · 2026-12-17 20:15 KST**　[12 月 17 日示教审计与暂停点](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/验收报告.html) · [单向采集协议](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/采集协议.html)。仅离线，主段 10,382 图、532 组状态、129 次手机按键。真实目标 0，尚无新六轴复验，手机配对维持结束，实机暂停。

**M3S-NVS-001 · 2026-12-17**　[串口与 NVS 核查](M3S-NVS-001.md)。仅检查端口和官方示例，未擦除、未重启。

**M3S-PHONE-003-UNPAIR · 2026-12-17 15:59 KST**　[本次手机配对已结束](M3S-PHONE-002.md)。现场按键记录 0，保留文件。

**M3S-PHONE-003 · 2026-12-17 15:51 KST**　[重建只读按键看板、手机配对与隔离复现](M3S-PHONE-002.md)。配对通过，未试按真机。

**M3S-WEB-006 · 2026-12-17 15:41 KST**　[原地址直连与被动反馈](M3S-WEB-001.md)。控制板实时推送仍显示手腕和夹爪反馈异常，继续[暂停运动](SAFETY.md)。

**M3S-WEB-005 · 2026-12-17**　[两次静止复查和离线模拟](M3S-WEB-001.md)。随后用户自行重启，ST 关闭，实机按键异常未排除。[先处理防坠和安全停机](SAFETY.md)。

**M3S-WEB-004 · 2026-12-17 15:08 KST**　[电脑双向查询通过，已清除 Wi-Fi 配置文件](M3S-WEB-001.md)。J5、J6 反馈异常，未试动或重启。[安全处置](SAFETY.md)优先。

**M3S-WEB-003 · 2026-12-17 · 非预期动作未排除**　[手机改用 AP 直连与离线排查](M3S-WEB-001.md)。按[安全记录](SAFETY.md)暂停实机运动，电脑不接入。

**M3S-WEB-002 · 2026-12-17**　[三键测试页与原厂十二键页的区分](M3S-WEB-001.md#m3s-web-002)。三键测试页不能控制设备。用户已获独立使用原厂页的入口说明，手机实际响应待核实。

**M3S-PHONE-002 · 2026-12-17 · 同步程序已删除**　[删除记录和历史只读实验](M3S-PHONE-002.md)。旧电脑看板拒绝连接，手机截图只显示访问历史。手机原厂网页的连通性待核实。

**M3S-PHONE-001 · 2026-12-17**　[三星手机全程示教与 SmolVLA 旁观](M3S-PHONE-001.md) · [网页功能](M3S-WEB-001.md)。手机手动红球入筐获用户确认，后续画面见球在筐内。手机录屏 129 次按键、5 份旁观预测。完整成功段没有实机关节与画面配对，未通过自动抓放。

**2026-12-17 · M3S-002.1-PARK-001**　断电事件后用户已自行上电，当前状态以最新交接为准。空载撤离和收爪已结束，随后发生断电下落。正常关机改为先按[实拍参考](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/park-reference.png)安全收拢并确认失电承重，实机方法待验证。先查看[最新暂停点](../../NEXT_TASK.md)和[安全记录](SAFETY.md)，下方旧阶段验收按各自日期保留。

2026-12-09（Asia/Seoul）。M3S-001-PREP-001 从 CALIB-SEARCH-001.8 关闭状态恢复。第三方 SmolVLA 模型、数据集和既有实验保留，Action Adapter 继续锁定。后续路线采集本机 M3-S 的标定和示教，跨型号映射恢复已结项。

| 编号 | 工作与状态 | 档案 |
|---|---|---|
| M3S-001.1.1 | 历史核对完成。复用 VLA-DEV-005 单臂准备及 MAN-007 到货步骤。DEMO2-001 仍是独立的 Demo 2 基础复核编号 | [实验](EXPERIMENTS.md) |
| M3S-001.1.2 | 环境只读核对完成。USB 转发实测待现场 | [硬件与环境](HARDWARE.md) |
| M3S-001.1.3 | 官方接口静态审计完成。实机版本及停止行为待核实 | [接口知识](KNOWLEDGE.md) · [安全](SAFETY.md) |
| M3S-001.1.4 | 现场验收方案已准备 | [验收](ACCEPTANCE.md) |
| M3S-001.1.5 | 独立档案已建立，ARM-DOC-001 已登记 | [问题记录](ERRORS.md) |
| M3S-001.2 | 到货与上电已归档，Windows/WSL2 网络和 Python 被动状态已验证，完整现场验收待补证 | [验收记录](ACCEPTANCE.md) · [状态模块](../readonly_state.py) |

官方软件准备专项见 [M3S-SW-001](M3S-SW-001.md)。

历史关联保留在 [VLA-DEV-005 与 MAN-007](../../HARDWARE_ONBOARDING.md)、[DEMO2-001](../../demo/NEXT_TASK.md)、[CALIB-SEARCH-001](../../smolvla/records/CALIB-SEARCH-001.md)。准备阶段的历史暂停点为 **M3S-001.2 / WAITING_FOR_USER_HARDWARE_ACCEPTANCE / ZERO_HARDWARE_COMMANDS**。

2026-12-16 恢复后，现行暂停点为 **M3S-001.2 / READONLY_NETWORK_VERIFIED / PENDING_ONSITE_EVIDENCE**。优先补录原厂 OLED 实机版本和现场固定、供电、物理停止准备与 USB/串口证据，再推进 WORKSPACE-001。[实测结果](ACCEPTANCE.md) · [复现命令](EXPERIMENTS.md#m3s-0012--2026-12-16)

## 联合软件准备

- [M3S-CAM-SW-001](M3S-CAM-SW-001.md) · RoArm-M3-S 与 CAM-001 联合结果及软件暂停点。
- [M3S-SW-001-RECOVERY-001](M3S-SW-001-RECOVERY-001.md) · CP210x、Arduino、固件收尾。
- [CAM-SW-001](CAM-SW-001.md) · 摄像头归档、环境、工具及离线验收。
- [CAM-CAL-SEARCH-001](CAM-CAL-SEARCH-001.md) · 厂家标定资料检索。

- [CAM-FAST-TRACK-001](CAM-FAST-TRACK-001.md) · CAM-001 实机直采、Windows→WSL、单相机接口和 CAM-STORAGE-001。

- [CAM-FAST-TRACK-002](CAM-FAST-TRACK-002.md) · CAM-001 MJPG、20Hz 采样、四颜色视觉与 CAM-DOC-006。

- [CAM-001.7](CAM-001.7.md) · 720p MJPG 实拍内参标定已完成，精度满足当前任务。

- [CAM-FAST-TRACK-003](CAM-FAST-TRACK-003.md) · 单摄像头双红追踪、视觉记录与状态同步接口。

- [CAM-001.7-INT-001～005 + CAM-001.8-PREP-001](CAM-001.7-INT.md) · 内参集成回放验收、棋盘外参工具与 TF 离线接口。

CAM-001.7 已结项，复用内参和通过回放验收的集成。传统视觉默认针孔，保留鱼眼。CAM-001.8-PREP-001 外参工具已通过离线验收，真实基座外参、实时现场效果及真实时间同步待实机联合验收。

## M3S-PLAN-UPDATE-001 · 2026-12-12

路线、器材与规范已归档。沿用 FAST-DEV-001 和 AUTO-DEV-001，以实机自主抓放 MVP 为主线。首版采用单摄像头、单机械臂、单目标、单任务。冻结的仿真 DEMO-V1 独立保留，第三方 Action Adapter 继续锁定。云端 GPU 暂停，正式付费训练另行授权。[开发规范](../../../AGENTS.md#fast-dev-001--smolvla-实机抓取-mvp) · [现场验收](ACCEPTANCE.md)

| 顺序 | 编号 | 阶段及状态 |
|---:|---|---|
| 1 | M3S-001.2 | 到货、网络和被动遥测已记录，待补齐版本及现场硬件证据 |
| 2 | WORKSPACE-001 | 桌柜平台布置与固定，尺寸已由用户确认，正式安装待定。[平台与器材](HARDWARE.md#workspace-001--桌柜实验平台) |
| 3 | M3S-002 | 关节及夹爪标定，待硬件验收与固定 |
| 4 | M3S-003 | 实机控制接口，待关节映射、限位、全连杆碰撞防护和停止验证 |
| 5 | CAM-001.8 | 真实外参标定，工具离线通过，等待固定安装与独立实测参考点 |
| 6 | CAM-DATA-002 | 真实图像与关节状态同步，合成验证通过，等待实机时钟和映射验证 |
| 7 | M3S-005 | GUI 与键盘辅助示教，待安全控制与图像／状态链路可用 |
| 8 | M3S-006 | 采集和验收本机训练数据，先试验回合再扩充 |
| 9 | M3S-007 | SmolVLA 微调，待数据验收及必要授权 |
| 10 | M3S-008 | 实机自主抓放部署，待模型与执行链路验收 |
| 11 | VLA-M3S-V2 | V1 通过后开展红、绿四物体连续分类 |

### M3S-002 · 关节和夹爪

优先复用原厂舵机参数和运动学模型。关节标定核对零点与实物姿态、正负方向、指令与反馈到物理角度的映射、ROS2 与 LeRobot 关节顺序和安全运动限位。夹爪核对开合方向、最大有效开口、舵机反馈到实际开口宽度的映射，先测 5～10 组。验证方块和约 65 mm 球的适配性，避免撞击机械限位及持续堵转。初期工程目标为关节角度误差约 3° 以内、夹爪宽度误差约 2 mm 以内、末端定位误差约 5 mm 以内，均为暂定项目目标，厂商保证值以厂家资料为准。

### M3S-005 · 示教

优先采用 GUI 加键盘辅助示教，无需添置主从机械臂。最小版本提供六关节状态、基础关节和末端控制、夹爪开合、摄像头实时画面、安全停止与复位、语言任务输入、Episode 采集启停及失败回合标记。

### M3S-006 · 数据采集

仅用 CAM-001，源流 1280×720 MJPG，保存原始图像及内参版本。数据集采样目标 15 Hz，按实测同步能力调整，使用统一时间基准。每帧记录 RGB、六维真实关节反馈、六维实际发送的目标动作、时间戳、Episode 编号、Frame 编号和语言指令。状态和动作各自来自实际反馈与实际发送记录，禁止复制状态作为动作标签。

按当前 LeRobot 版本转换兼容数据集。训练与验证按完整 Episode 划分，避免相邻帧泄漏。质量检查涵盖图像缺失、时间同步、动作映射、异常值、越界和失败回合。

### M3S-007 · 2026-12-12 历史微调与任务版本

SmolVLA 为主模型，π0 为备用。模型分别保存为 SmolVLA-M3S-V1、V2、V3。后续版本可沿用上一版权重并混合早期数据以降低遗忘风险。数据量、Batch Size、Learning Rate 和 Training Steps 根据实测效果决定。各版均采用单摄像头、单机械臂和独立模型目录。

| 阶段 | 目标与示教规模 | 示例语言指令 |
|---|---|---|
| VLA-M3S-V1 | 在安全区改变单方块初始位置，抓放至指定白框，验证视觉、语言、动作闭环。两框建议从 V1 起固定位置。先采 5 个试验回合，首批 30 个有效正式回合，按效果补到 50 个 | `Pick up the block and put it in the box.` |
| VLA-M3S-V2.1 | 指定颜色方块抓放，暂定红色和蓝色，颜色待用户确认 | `Put the red block in the left box.` / `Put the blue block in the right box.` |
| VLA-M3S-V2.2 | 区分两种颜色并连续分拣至两框。V2 共建议新增 60～100 个有效示教回合 | `Sort the blocks by color.` |
| VLA-M3S-V3.1 | 颜色与形状联合选择，区分方块和球 | `Pick up the yellow ball and put it in the left box.` |
| VLA-M3S-V3.2 | 多物体场景中按语言指定物体与目标框 | `Pick up the yellow block and put it in the right box.` / `Pick up the red block and put it in the right box.` |
| VLA-M3S-V3.3 | 验证未见过的物体位置及任务组合。V3 先采 80～120 个新增有效回合，再按效果补充 | 在已有句式中组合未见过的目标与目标框 |

V3 数据覆盖同色不同形状、同形状不同颜色、同一物体放入不同框、多个干扰物同时出现及初始位置变化。先确认 OBJ-001 的重量与夹爪适配性，其他颜色球暂缓采购。

### M3S-008 · 部署

已有第三方 SmolVLA CPU 离线推理约 7.1 秒，每次输出 50 个动作时间步。该耗时对应模型推理。优先评估本地 RTX 3050 Ti、适用的半精度和异步动作块推理，低速安全执行并按新观测重新预测。调整执行频率须遵守训练数据的时间尺度及动作语义。首版可接受短暂的推理等待。GPU 采购和云端推理服务暂缓，大型数据、模型及实验输出统一存到 F 盘。

## WORKSPACE-001.3～001.4.1 · 现场布置与视觉

WORKSPACE-001.3 尺寸与 WORKSPACE-001.4 安装布局已归档。WORKSPACE-001.4.1 短测确认 CAM-001 实时传输与检测界面，暂停于 `LIVE_TRANSPORT_VERIFIED / PENDING_ONSITE_VISUAL_CONFIRMATION`。M3S-001.2 现场硬件证据仍待补齐。[尺寸及布局](HARDWARE.md#workspace-0013--安装后尺寸--2026-12-16) · [验收](ACCEPTANCE.md#workspace-00141--现场视觉验收)

WORKSPACE-001.4.2 已完成视觉环境排查，现行视觉暂停点为 `DIAGNOSED / WAITING_FOR_LIGHTING_AND_CAMERA_ADJUSTMENT`。[问题记录](ERRORS.md#workspace-00142--2026-12-16)

WORKSPACE-001.4.3 已启用实测最大视野的 1080p 原图预览，暂停于 `MAX_FOV_PREVIEW_ACTIVE / PENDING_ONSITE_CONFIRMATION`。[视觉验收](ACCEPTANCE.md#workspace-00141--现场视觉验收)

WORKSPACE-001.4.4 固定 ROI 已通过回放，用户正式选区已保存并通过重载，状态为 `WORKSPACE-001.4.4 / ROI_SAVED_AND_RELOAD_VERIFIED`。[视觉验收](ACCEPTANCE.md#workspace-00141--现场视觉验收)

M3S-OFFLINE-PREP-001 完成相机 1080p／ROI 离线准备、桌柜碰撞原型和故障门控验证。当前暂停于 `OFFLINE_VERIFIED / WAITING_FOR_LIGHTING_AND_ONSITE_SAFETY_EVIDENCE`，实机顺序及 M3S-001.2 现场待证沿用既有记录。[离线结果](EXPERIMENTS.md#m3s-offline-prep-001--2026-12-16)

## VLA-M3S-V1／V2 · 现行实验目标 · 2026-12-16

单摄像头、单机械臂。四种实验物体为红球、绿球、红色长方体及绿色长方体，目标为左右两个白色收纳框。两阶段均由端到端 SmolVLA 根据视觉、语言和机器人状态产生动作。硬件适配、动作转换、碰撞检测、安全门控与结果评估可独立实现。实验决策链禁止以 HSV、预设抓取坐标或传统任务规划代替模型。

| 编号 | 任务 | 实验指令与验收 |
|---|---|---|
| VLA-M3S-V1 | 从四种物体中按语言指定目标和目标框，一次完成一个抓放 | `Put the red ball into the left basket.` 核查选中色形对应物体、目标框和完整动作闭环。 |
| VLA-M3S-V2 | 一次指令触发四件的连续颜色分类，左红右绿 | `Sort the objects by color. Put all red objects into the left basket and all green objects into the right basket.` 核查四件归属和连续完成情况。 |

优先以现有权重和公开数据尝试无需自行采集训练数据的方案，效果经验证不足时才考虑少量本机示教微调。MVP 先 V1 后 V2，保留上表的历史任务编号和开发档案。[SMOL-M3S-PREP-001 模型审核与验收路线](../../smolvla/records/SMOL-M3S-PREP-001.md)

现行硬件子步骤为 `M3S-001.2 / PAUSED_BY_USER / BOOT_AND_PASSIVE_FEEDBACK_VERIFIED`。Wi-Fi 为主链路，串口补查暂缓。1080p 内参优化和精确外参暂缓，实拍内参仍为候选。V1／V2 优先使用单摄像头 1080p 原图，正式 ROI 可选。训练数据采集与训练暂缓，保留单路动作误差风险记录。硬件验收后进入 M3S-002。[现场验收](ACCEPTANCE.md#m3s-00121--wi-fi-主线现场验收第一项--断电外观检查) · [模型审核](../../smolvla/records/SMOL-M3S-PREP-001.md)
