## DAY-CLOSE-20261205 · 当前记录

| 编号 | 状态 | 来源与范围 |
| --- | --- | --- |
| ACC-001 | 通过 | 用户报告系统启动通过。 |
| ACC-002 | 通过 | 用户报告 RViz 演示界面调整通过。 |
| ACC-003.1–7 | 已完成 | 用户报告 OBS 配置为 1920×1080、30 FPS、NVENC H.264、Hybrid MP4。 |
| ACC-003-ERR-001 | 已恢复 | 用户报告录像保存路径错误，创建目录后恢复正常。具体路径未提供。 |
| ACC-003.8 | USER_VERIFIED | 用户完成 OBS 试录并确认视频播放正常。本轮未取得试录文件。 |
| ACC-004 | COMPLETED | 用户完成红色圆柱体抓放，并报告截图显示 COMPLETED。本轮未取得可对应的截图原件或当次程序日志。 |
| ACC-005 及后续 | 待用户确认 | 剩余功能验收和正式录制归档待完成，整体未验收。 |

当前范围为本机 Mock 用户验收。历史 Gazebo 物理夹持验收标准见下方日期条目。

[当日归档及证据范围](../daily_logs/2026-12-05.md)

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

### 现行正式验收

两版各 5 次，分别至少 4 次成功（80%）。选对红/蓝圆柱体，实际物理夹持并使物体世界 Z 相对初始至少上升 30 mm，连续至少 3 仿真秒无外部支撑，开夹自然下落。无非目标误抓或安全违规。每轮至多自动重试一次，保存全部失败和成功；两场景及左右位置须覆盖。历史 100 mm 口径保留作历史。

---

## D01-REV-001 · 2026-12-01

用户授权将 D01 改为 **方案 A 平面工作台**。方案 C 限位工作台为 **SUPERSEDED**，原始试验、失败证据及 SHA256 保留。当前台面 220×340 mm、顶面 Z=190 mm，无挡板、凹槽和隐藏支撑。红蓝球各一，初始化直径 30 mm、各 10 g、间距 100 mm，重力 9.81 m/s²。Scene-001 红左蓝右，Scene-002 蓝左红右。球体自由滚动，冷启动复位。官方原始机械、运动链、夹爪和碰撞几何保持。以下方案 C 条款为历史。

现行 100 mm、连续 3 仿真秒、每版 5 次及至少 80% 验收保持。

# 当前验收 · VLA-DEMO-001

- 每版 5 次标准独立实验，至少 4 次最终成功（80%）。两版合计 10 次。每版覆盖两个颜色与两种互换场景，冻结场景及试次顺序后开始；按每轮最终结果计数，保留初次与重试日志，最多一次自动重试。
- 成功须同时满足颜色选择正确、真实物理夹持、球心相对于初始世界 Z 实际垂直上升至少 100 mm、在阈值以上连续保持至少 3 仿真秒、开夹后自然下落、无非目标误抓。
- 保存配置哈希、场景/目标、图像与 TF、球体轨迹、仿真时钟、控制反馈、尝试次数、结果及失败原因。真值仅写验收记录。双侧接触是诊断阶段。
- 用户本人独立操作，使用 OBS Studio，每个视频 1–3 分钟。保留全部成功与失败记录。

以下历史候选验收为 **SUPERSEDED**（30 mm、10 次或 20 次等旧配额）。

# 共享验收候选

| 项 | 初始门槛 |
| --- | --- |
| 选择 | 红、蓝各至少 5 个独立初始试验，固定记录世界、颜色、球位、文本及结果。两种颜色都覆盖位置交换 |
| 视觉 | 实测图像、像素球心、时刻、CameraInfo、有效外参和 base_link 目标入日志。建议 XY P95≤10 mm、Z P95≤5 mm，且须满足确认的抓取误差预算 |
| 物理 | 双侧持续接触后抬升至少 30 mm，连续保持至少 3 仿真秒，同时检查夹爪相对位姿、穿模及非目标物体 |
| 释放 | 用户或任务开启夹爪后有真实下降与落地轨迹，记录释放前后球高和碰撞。稳定落地后结束该轮 |
| 安全 | 错误、缺色、歧义、无视觉、超时或无有效路径均无新动作；执行中停止取消已有轨迹，复位不得消费旧队列 |
| 独立操作 | 用户本人按命令启动、查看、输入、换色、停止、复位并完成屏幕录制 |
| V2 专项 | 真实 π0 的输入、模型 ID、输出动作序号、位宽和执行证据可追溯；强制满足仿真与真实部署隔离 |

建议讨论的整体验收门槛为每色各 5 次中至少 4 次完成全流程，误抓非目标和错误指令触发运动均为 0。分开报告两色成功率、位置交换子组和所有失败，重试前失败保留。停止用例包含已有动作在途时触发。真值记录仅用于评分，禁止参与视觉定位、规划目标或补偿。实验编号、world SHA256、机器人配置、模型或规则版本、场景变体、日志路径和用户录屏记录均入档。D00 尚未执行任何新增验收。

## OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

用户反馈原文“我已经操作完了，非常完美。”已归档。最新独立运行 `official009-ui-run-RsD3qV` 核实 Plan Task → Check Safety → Start Task 及一轮成功抓放。第二轮、执行中 Stop Task 与 Reset Scene 缺少本次独立记录。 首轮 FK 抬升 30.010291 mm、撤离 30.010624 mm，采样最小净空 5.39405 mm，Action=4、MoveIt=1、home_ok=true。XY 偏差约 11.339 mm。

现行暂停点为 OFFICIAL-009-UI-001.8 · **EVIDENCE_INCOMPLETE / PAUSED_BY_USER**，等待用户下一步指令。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。XY 放置偏差、异常关停、DDS 权限隔离保持 OPEN。本次确认用户 RViz2 会话仍在运行，进程由用户保留。[独立验收归档](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-CLOSE/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。 四轮安全筛选净空均 5.39405 mm，抬升 30.007285–30.010291 mm、撤离 30.010624 mm，MTC=4/MoveIt=1、home_ok=true，放置终态无附着。最终取消与重置复验通过。[球体开发验收](../outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

## OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

球体 OFFICIAL-009-B.7 已按 run-JU7cby 登记 COMPLETED / USER_VERIFIED。[球体验收归档](../outputs/VLA-DEMO-001/OFFICIAL-009-B.7-CLOSE/REPORT.md)。圆柱 UI-001.8 仍为 EVIDENCE_INCOMPLETE。

UI-002.1–.4 完成，在独立域 96 的同一 RViz、管理器和 Mock 中通过 T01–T14 与四轮交替抓放。UI-002.5 已准备统一入口，当前暂停等待用户独立验收。正式 A/B 延期，GPU_PAUSED_BY_USER。保留 XY 偏差、Reset 偶发超时、关停异常与 DDS 权限问题。[统一实验归档](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/REPORT.md)。

HUM-030.1–.5 为理论初步学习，HUM-030.6–.10 后续。[学习与实现依据](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/HUM-030.md)。

## OFFICIAL-010-FAST-TRACK-001 · 2026-12-04

OFFICIAL-009-UI-002.5 = USER_ACCEPTANCE_SKIPPED_BY_USER，UI-002.1–.4
和 T01–T14 开发证据保留。[用户授权记录](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-002.5-SKIP/REPORT.md)。

OFFICIAL-010.1–.7 本机 Mock 开发验证完成。Scene 01/02 双物体共存，T01–T12
通过，四轮指定目标抓放与两个连续顺序均已用运行反馈与 CDR 核实。离线非目标碰撞
负例被拒绝，执行期间选择锁定，Stop 后恢复两物体。当前停在 OFFICIAL-010.7，
等待用户下一步指令。正式 A/B 延期，GPU_PAUSED_BY_USER，未进入 OFFICIAL-011。
[实验记录](../outputs/VLA-DEMO-001/OFFICIAL-010/REPORT.md)。
