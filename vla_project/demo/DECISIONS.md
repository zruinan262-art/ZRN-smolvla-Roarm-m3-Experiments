## DAY-CLOSE-20261205 · 当前记录

1. 冻结 Demo 1 功能开发。
2. 停止增加悬停、独立夹爪控制等扩展功能。
3. 停止 Demo 1 压力复验。
4. 2026-12-06 完成 Demo 1 正式录制及归档。
5. Demo 1 收尾后转入真正的 π0 VLA Demo 2 开发，从 DEMO2-001 基础复核起步。
6. FRICTION-001 和 Gazebo 物理夹持分析继续暂缓。

云端 GPU 暂停状态为 GPU_PAUSED_BY_USER，重启须独立授权。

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

### 生效修订

**D01-REV-002** 覆盖旧球体抓取物定义。保留 D01-REV-001 的方案 A 平面工作台。官方依据为 waveshareteam/roarm_ws，ros2-humble，提交 40dbd84b553695212fab713e8465f817ba95454d。MTC 的 roarm_config.yaml 22–27 行给出高度 0.05 m、半径 0.01 m，pick_place_task.cpp 80–87 行定义 CYLINDER。它是规划碰撞物体，尚无此示例的 Gazebo 摩擦抓取验收证据。固定源码、Blob 校验、参数见独立收尾档案。

**D06-REV-001** 抬升门槛由 100 mm 改为物体世界 Z 实际至少 30 mm。3 仿真秒、自然释放、实际物理夹持、正确目标、无误抓或安全违规、最多一次自动重试继续适用。历史 100 mm 阈值和球体失败记录原文保留。

---

## D01-REV-001 · 2026-12-01

用户授权将 D01 改为 **方案 A 平面工作台**。方案 C 限位工作台为 **SUPERSEDED**，原始试验、失败证据及 SHA256 保留。当前台面 220×340 mm、顶面 Z=190 mm，无挡板、凹槽和隐藏支撑。红蓝球各一，初始化直径 30 mm、各 10 g、间距 100 mm，重力 9.81 m/s²。Scene-001 红左蓝右，Scene-002 蓝左红右。球体自由滚动，冷启动复位。官方原始机械、运动链、夹爪和碰撞几何保持。以下方案 C 条款为历史。

# VLA-DEMO-001 · D00–D08 最终决策

| 编号 | 当前有效决策 |
| --- | --- |
| D00 | 优先复用已有 ROS2、Gazebo、MoveIt2、LeRobot、π0 及远程推理实验成果。 |
| D01（历史，SUPERSEDED） | 方案 C 限位工作台。一台 RoArm-M3，红球、蓝球各一个，初始直径 30 mm、各 10 g、初始球心间距 100 mm，重力 9.81 m/s²。Scene-001 红左蓝右，Scene-002 蓝左红右。挡板仅限制初始滚动，禁止辅助托举。允许实验优化球体尺寸、质量、摩擦、接触和运动参数，正式验收前冻结配置。 |
| D02 | 保留官方原始机械结构、运动链、夹爪几何及碰撞结构。禁止修改夹爪结构。 |
| D03 | 优先 Waveshare 官方相机方案，精确安装参数待核对；初始性能可试 320×240、15 仿真 FPS。 |
| D04 | OpenCV HSV 红蓝识别、单目几何定位、ROS2 TF 坐标转换。Gazebo 真值只供验收，禁止作为抓取目标输入。 |
| D05 | V1 中英文规则解析，支持完整任务和独立动作指令。V2 使用 π0，不额外引入 LLM。 |
| D06 | 混合规划，优先复用官方 MoveIt2 和 MTC，坚持真实物理抓取，每轮最多一次自动重试。 |
| D07 | 独立与一键两种启动方式。Gazebo、RViz2、OpenCV、Ubuntu 终端四窗。用户逐模块学习、独立操作并亲自录屏。 |
| D08 | 每版 5 次独立标准实验，最终至少 4 次成功（80%），两版共 10 次。OBS Studio，每个视频 1–3 分钟，保存全部成功和失败记录。 |

当前物理验收采用球体垂直抬升至少 100 mm、连续保持至少 3 仿真秒，再自然释放，详见 [验收](ACCEPTANCE.md)。历史 30 mm 抬升及 10 次、20 次标准实验方案均标记 **SUPERSEDED**；两版现行合计 10 次适用。历史实测与失败事实保留。

## OFFICIAL-FIRST-001 · 2026-12-02 · 官方原版优先

VLA-DEMO-001 首次完整演示采用 Waveshare RoArm-M3 官方 MTC、原版场景与参数。用户授权本演示在 MoveIt Planning Scene 中 attachObject 和 detachObject。官方 mock 规划场景执行、Gazebo 接触与摩擦、实体机械臂夹持分别验收。暂停红蓝双圆柱、30 mm 抬升、3 秒保持、Gazebo 摩擦、SeededJTC、Effort/Velocity、OpenCV、自然语言、V2 及 π0 VLA。历史规则、档案及失败证据原样保留。GPU_PAUSED_BY_USER。

OFFICIAL-001 至 OFFICIAL-006 已完成。官方原版第二轮一次完整成功，Action SUCCEEDED / MoveIt SUCCESS (1)。阶段和证据见 [验收记录](../outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md)。停止自动运行，等待 OFFICIAL-007 用户独立验收。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

[验收与复用基线](../outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md#official-007-close--2026-12-02--用户独立验收) · [OFFICIAL-008 候选计划](../outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。此前暂停点仍作为历史记录。

复用基线为 Waveshare roarm_ws 的 ros2-humble 固定提交 `40dbd84b553695212fab713e8465f817ba95454d`、RoArm-M3 官方 MTC YAML 和原版 MoveIt mock 启动链。复用现有 ROS 2 Humble 工作区与构建，使用本机隔离 ROS 域。收尾未修改官方源码、运行实验、安装软件、连接实机或云端、提交、推送或上传。


## OFFICIAL-008 · 2026-12-02 · 官方 mock 桌面抓放

OFFICIAL-008.1–.6 完成。台面 Z=0.15 m，圆柱初始底面 Z=0.15 m，释放后底面 Z=0.1501001573 m。首次完整执行为 SUCCEEDED / SUCCESS (1)，圆柱仍在绿色台面有效范围内。
OFFICIAL-008.7 的独立验收说明已备，等待用户操作。自动运行停止，GPU_PAUSED_BY_USER。OFFICIAL-007 仍为 PASS / USER_VERIFIED。
[运行及故障证据](../outputs/VLA-DEMO-001/OFFICIAL-008/REPORT.md) · [独立验收](../outputs/VLA-DEMO-001/OFFICIAL-008/REPRODUCE.md)。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](../outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](../outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009 · 圆柱体与球体对照计划补充

OFFICIAL-009-A 为圆柱体主线，沿用 OFFICIAL-009.1–.7。新增 OFFICIAL-009-B.1–.7
球体对照候选，先完成 A 再执行 B，建议正式对照每组 5 次独立尝试并纳入失败样本。
OFFICIAL-008 冻结基线和历史 Gazebo 球体物理夹持失败记录保留。
[对照计划与源码核对](../outputs/VLA-DEMO-001/OFFICIAL-009-AB-PLAN/PLAN.md)。

仅归档计划，OFFICIAL-009 = CANDIDATE / NOT_RUN。PAUSED_BY_USER，
GPU_PAUSED_BY_USER。等待明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009-A · 2026-12-02 · 圆柱体安全路径

OFFICIAL-009.1–.6 完成。Mock 首次开发验收及三次独立复验均成功。30 mm 抬升、
放置后沿 world +Z 撤离和任务 Action 均获验证。最小非接触采样净空为 3.547 mm。
离散碰撞检查有分辨率限制，历史 #1 仍为疑似侵入，实际轨迹缺失。
[实验记录](../outputs/VLA-DEMO-001/OFFICIAL-009-A/REPORT.md) · [OFFICIAL-009.7 独立验收](../outputs/VLA-DEMO-001/OFFICIAL-009-A/REPRODUCE.md)。

已停止自动开发，等待用户独立验收。OFFICIAL-009-B.1–.7 保持 NOT_RUN，
GPU_PAUSED_BY_USER。OFFICIAL-008 基线和历史证据继续保留。


## OFFICIAL-009.7-PREP · 基础版用户独立验收

OFFICIAL-009.1–.6 为 COMPLETED，四轮开发验证保留。OFFICIAL-009.7 为
WAITING_USER_VERIFICATION，尚未独立运行。采用单窗口 RViz 基础版，保留
Motion Planning 与 Motion Planning Tasks。双终端命令、记录器、FK 与关停日志见
[用户教程](../outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/USER-VERIFICATION.md)。新增 [OFFICIAL-009-ERR-XY-001](../outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/OFFICIAL-009-ERR-XY-001.md)，四轮已报告放置
XY 误差均值 26.7745 mm，尚未解决。GPU_PAUSED_BY_USER，OFFICIAL-009-B.1–.7 NOT_RUN。


## OFFICIAL-009.7-RECOVERY-001 · OFFICIAL-009.7-ERR-001

用户现场确认 .7.1 基础版 RViz 双面板、单 MoveGroup 与三个 active 控制器。
.7.2 因用户终端缺少 rg 提前退出，原 observe.jsonl 已有完整关节反馈，未运行抓取。
冻结入口保留。追加入口使用 GNU grep，并区分匹配、无匹配与工具或文件错误。
[新验收流程](../outputs/VLA-DEMO-001/OFFICIAL-009.7-RECOVERY-001/USER-VERIFICATION.md)必须使用新证据目录，原用户首次失败记录保留。

OFFICIAL-009.1–.6 COMPLETED，OFFICIAL-009.7 WAITING_USER_VERIFICATION，
OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。等待用户亲自重试。


## OFFICIAL-009-UI-001 · RoArm Task Control

本机 Mock 在同一 RViz 增加五按钮。具有独立管理器、原安全筛选和单 MoveGroup。
已验证真实 GUI 开始与停止，以及三轮服务驱动的抓放与重置。用户最新 OFFICIAL-009.7
原始程序证据通过离线复算，完整抓放视觉确认未明确反馈，历史状态不代签。
[开发与测试报告](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/REPORT.md) · [用户独立验收](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/USER-GUIDE.md)。

恢复点 OFFICIAL-009-UI-001.8，自动运行已停止，等待用户亲自操作。
OFFICIAL-009.1–.6 保持 COMPLETED，OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。


## DAY-CLOSE-20261203 · 收尾与暂停

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../outputs/VLA-DEMO-001/DAY-CLOSE-20261203/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](../outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。[球体开发验收](../outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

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
