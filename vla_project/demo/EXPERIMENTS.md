## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

EXP-003 最低验收通过。Scene A 红圆柱、Scene B 四物体分别完成抓放并返回 Home。Scene C 拒绝并复位，执行中 Stop 后复位，EXP-001/002 切换和指令解析冒烟通过。

[专项报告及证据](../outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

正常 RViz 专项 A–H 通过。红圆柱三次、蓝球一次、四物体分类和 Scene B 避障均完成。Scene C 拒绝、Stop、Home 复位和旧授权拒绝通过。

[专项报告与证据](../outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

视觉完整性、同帧预览、逐件抓放与安全拒绝验证均有原始记录。

[本轮报告、证据和暂停点](../outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

视觉、队列、障碍与控制的最低功能矩阵、实际坐标、规划与 FCL 量测、失败和关停异常，见本轮独立报告和原始证据。既有 ACC、OFFICIAL 和稳定版历史编号保留。

[本轮报告与暂停点](../outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

---

## DAY-CLOSE-20261205 · 当前记录

本次仅归档用户操作和核查历史证据完整性。昨日两份收尾及稳定性归档共 2,183 条 SHA-256 校验通过。

12 月 4 日程序证据保留原判定。DEMO-V1-STABILITY-001 的 T01–T07 通过，T08 因 STALE_VISION 在运动前拒绝，T09–T20 为 NOT_RUN。MoveGroup 与 RViz 关停异常沿用历史记录。该压力复验停在 DEMO-V1-STABILITY-001.7，用户决定停止续跑。今日工程检查限于文件完整性和可见进程，未重跑功能用例。

今日 ACC-004 的 COMPLETED 据用户报告的截图状态登记，属于 Mock 界面结果。ACC-003.8 由用户确认实际试录播放。截图和试录文件本轮未定位。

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

本轮为档案收尾，新增球体、圆柱体、Effort、Velocity 动态试验为零。历史球体载荷结果维持 BLOCKED。

---

## PHASE-02-RECOVERY-005 · 2026-12-02

001.5-R.10–R.15 离线技术路线评审完成。现行首次 10 mm 无支撑载荷转移仍为 **BLOCKED**；准确暂停点为 **001.5-R.15 等待用户选择并授权**。优先评估 C（独立 J6 Effort），建议项目自有单轴控制器作为实施候选，已安装 Effort GripperActionController 仅可作为将来有安全监督的空载接口对照。B（位置加接触反馈）为备用。仍保留 D01-REV-001、方案 A 平面台、SeededJTC 与原始机械、夹爪和碰撞几何。J1–J5 继续使用已验收位置轨迹基线。

本轮只做离线审查、计算和归档。未切换控制接口，未启动仿真，未执行 Effort/Velocity、V2、GPU、实机、安装、上传、官方源码修改或 Git commit/push。GPU_PAUSED_BY_USER。001.5-R.16–R.19 已制定但未授权、NOT_RUN。未进入 001.2 或 PHASE-03。

### 技术依据

0.4.10 GazeboSystem 经 SetForce(0, cmd) 调用 ODE 力矩，单次 effort 裁剪及同向超速截断不提供主动制动或机械范围保证。URDF/SDF 仿真上限为 0–1.5 rad、0.6 rad/s、0.3 N·m。Effort state 只是 ODE 命令记录。被动历史无力矩时已见原生 2.0944 rad、NaN，不能假定主动 Effort 会避免。RECOVERY-004 空载两组通过，0.5 mm 带球保护仍触发。本轮由真实接触点重算的 J6 法向力臂中位 −53.534 mm、接触反力矩中位 +0.000916 N·m，仅用于几何与方向诊断。

下一阶段先等待用户授权。只在冷启动、唯一命令接口、有限值、原生和逐步限速、实测制动、超时锁存及独立暂停/终止准备完毕后做 R.16 空载。无载失败继续封锁带球。安全设计、历史证据、路线与验收见新证据目录。

## PHASE-02-RECOVERY-004 · 2026-12-02

保持 D01-REV-001、方案 A 平面台面、SeededJTC、官方原始机械结构与 0.6 rad/s J6 稳态/差分保护。001.5-R 历史分析、坐标系修正、空载对照及微量起抬证据已归档。两条空载轨迹代入原相同的手臂目标、时长与 J6 保持值均通过。空世界移去台面与球体，异常范围收敛至带球接触、桌面约束或直接位置写入的耦合，精确归因未定位。

20 mm 加深组历史预夹持的球侧固定/运动压向力约 0.02594/0.01683 N。坐标及符号统一后，两侧竖直合力 −0.00855 N，桌面 +0.10567 N。此时主要由桌面提供承载。保留 10 g 和原摩擦配置。详见新证据 LOAD_MECHANISM.md。

**BLOCKED：首次 10 mm 无支撑载荷转移。** 继续保持 GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码或结构均未在本轮授权。未进入 001.2 与 PHASE-03。

### 本轮对照与停止点

六组历史均保留触发前后各 100 ms 原生 1 ms 数据。ROS2 消息、二侧接触、球位、相对位姿全按原时标保留，缺样为 null。历史物理段缺少 J6 话题参考及取消时标，报告保留 J6 闭合命令、手臂计划开始、保护样本和取消终态。参考数据不做补值。

空载重放 20 mm 加深组 J6=0.27464 rad 和 30 mm 组 J6=0.41023 rad，复用手臂起抬目标和实际历史时长，均退出 0。实际起点有记录，未通过位姿重置使其相等。带球对照只对 20 mm 加深姿态执行 0.5 mm 微量起抬。台面预夹持 1.10 s，J6 话题参考保持 0.27464 rad。38.959 s 触发 J6 差分 0.61789 rad/s，原生速度 0.37205 rad/s，Action 取消确认，终态 5。球心有效抬升 0，启动和预夹持成功，安全载荷转移失败。未开展 1/2/5/10 mm 新试次或减重/摩擦调整。30/50/100 mm、3 秒保持和释放 NOT_RUN。本轮带球对照 1 组，未更换控制路线。

## PHASE-02-RECOVERY-003 · 2026-12-02 当前状态

采用 D01-REV-001 方案 A，保护 RECOVERY-002 的 SeededJTC、地面下移 2 mm、定时轨迹和逐物理步速度门控。控制器启动验收结论保留。重新计算的 30、24、20 mm 姿态均在台面通过无接触下探及 ≥1 仿真秒连续双侧接触，其中 30 mm 左右位置均有实测。球体仍由台面支持。

当前 **BLOCKED / 001.4.7 → 001.5 的首次 10 mm 悬空诊断**。首次起抬的 J6 逐物理步差分超限，均确认取消。30 mm 延长起抬至 6.7 仿真秒仍超限。无有效抬升，后续 30/50/100 mm、3 仿真秒保持、自然释放与正式验收尚未执行。没有进入 001.2 或 PHASE-03。

本轮仅本地隔离仿真，保留官方原始夹爪、运动链和碰撞几何。GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码和更换控制路线均不在本轮授权内。

### RECOVERY-003 物理诊断

历史 30 mm 首先由运动侧接触，J6≈0.4950 rad；双侧随后只共同出现约 0.16–0.17 s。球体在 J6≈0.489 rad 时越过 0.5 mm，最终沿夹爪近径向滚出约 11.73/11.77 mm。两侧首条报告法向离完全对置约 28.37°，运动侧法向的径向分量、关节继续闭合、球体转动和位移时序都支持侧推。历史碰撞点没有直接记录，sweep-audit.jsonl 提供基于测得关节与球心的最近 STL 点估计。24 mm 历史组在 17.790 s、J6≈0.79996 rad 下探触发固定侧接触，未闭合。新候选使用 0.45 mm 固定侧净空，按球径重算实际球心高度、TCP、俯仰约束、径向/横向位置和惯量，随后实测无接触下降。

- 30 mm 原姿态只缩短闭合角程至 J6=0.4935 rad，保持窗口 0 双侧帧，球体移动约 1.305 mm。侧推减小，稳定双侧未建立。
- 30 mm STL 修正 0.41023 rad：Scene-001 左和 Scene-002 右均取得 111 双侧帧、1.10 s，球侧向位移约 0.653 mm。两侧首次起抬仍触发 J6 差分 1.303/1.299 rad/s。
- 24 mm 修正 0.33055 rad：无接触下探与 1.10 s、111 帧台面双侧；首次起抬触发 3.517 rad/s。
- 20 mm 修正 0.28264 rad：1.10 s、111 帧台面双侧；首次起抬触发 2.051 rad/s。
- 30 mm 慢起抬对照延至 6.7 s，1.11 s、112 帧台面双侧；首次起抬仍触发 1.400 rad/s。减小手臂命令速度未解决该配置的 J6 超限。
- 20 mm 预载加深至 0.27464 rad，1.10 s、111 帧台面双侧；起抬仍触发 0.685 rad/s。两轴实际速度值仍分别记录，未抬高 0.6 rad/s 上限。
- 六次起抬均主动确认取消，Action 终态 5。球心一直在台面高度的数值波动范围。10 mm 未达到，30/50/100 mm、100 mm 保持与释放 NOT_RUN。
- 七个候选全部用原 10 g、球面 μ=0.6、夹爪 μ=0.2、相同双球物理值。按版本源码推导接触有效摩擦和估计承载见 FRICTION_AND_LIMITS.md。摩擦及质量变化 NOT_RUN。

准确暂停点：001.4.7 台面预夹持到 001.5 首次 10 mm 无支撑载荷转移。保持原始夹爪及速度保护，未进入 001.2 或 PHASE-03。

## PHASE-02-RECOVERY-002 · 2026-12-02 当前状态

001.4.3-R 启动与低幅轨迹恢复验收通过。项目自有 SeededJTC 在控制器激活时将最新 position state 预填到已借用的 position command，再调用原 JTC。安装的 GazeboSystem、controller_manager 和 JTC 源码及官方 RoArm-M3 结构保持。采用空世界 2 mm 地面修正，在三个独立启动各通过 ≥5 仿真秒稳态，低幅完成和取消回执通过。两种方案 A 完整平面场景均通过独立整机无目标稳态；继续使用 D01-REV-001。现场备用控制路线未启用。

整机稳态和低幅控制的通过范围由证据限定。原 0.4 秒开夹出现原生位置差分超速，两次均确认取消。按物理步差分重新计时后开展接近对照。完整抓取状态见该回合实验档。保持 GPU_PAUSED_BY_USER，未进入 001.2 或 PHASE-03。V2、云端、真实机械臂、安装、上传、Git commit/push、修改官方源码与几何均未授权。

## 机制与故障记录

- **BUG-001**：底座与地面初始接触后出现早期超速。下移地面 2 mm 已通过空世界及两场景整机静止诊断，基座世界 Z=0.0701 m，漂移小于 1 nm。完整物理抓取验收仍未完成，保留诊断修正状态。
- **BUG-002**：控制器接管位置跳变。F 组在 JTC 激活邻近的 1 ms 间隔出现 J3 −13.3886 rad/s 位置差分，而该样本原生 J3 速度字段约 +0.0484 rad/s。源码链为 read → 已活动控制器 update → manager 切模式和激活 → GazeboSystem write。JTC 激活可选择状态并排入 hold，但要等其后续 update 写入位置命令。旧命令在这一间隙仍可被消费。项目 SeededJTC 激活前写入当前值，通过启动/低幅验收，解除 001.4.3-R 接管阻塞。官方首条硬件写入时刻仍未直接观察。
- 三次独立冷启动各 5 仿真秒验收通过，另在新冷启动完成低幅 J6 +0.015 rad。Action 状态 4，误差约 0.0000503 rad。第二目标 +0.025 rad 发出后取消，回执接受、终态 5，随后观测 0.8 仿真秒，旧目标无继续执行。
- Scene-001/002 30 mm 平面双球，采用原固定基座与 2 mm 地面修正，各通过 5 秒稳态、桌面碰撞正对照与静止球心检查。台面尺寸、球初始状态和基座坐标未随地面改变，原始和当前场景参数已保存。
- 精确版本、函数、行号见 PHASE-02-RECOVERY-002/SOURCE_AUDIT.md。六轴、ROS2 参考、接口归属、启动日志和物理试次见 timeline.jsonl 与逐组证据。此轮均为 DIAGNOSTIC_ONLY。

### 物理阶段实际暂停点

001.4.3-R 控制器接管与低幅轨迹通过，001.4.3-R.7 两种方案 A 整机静止通过。后续暂停于 **001.4.7 稳定双侧夹持未通过**。30 mm 左右位置原 0.4 s 开夹均触发速度差分保护并确认取消。按 100 Hz 控制更新与 1 ms 物理步间隔重新计时后，首次 15 mm 预接近在对齐阶段碰球。提高为 35 mm 后，左右两组都完成接近和闭合，J6 约 0.8→0.46 rad、11.686 仿真秒；保持窗口双侧接触均为 0 帧，球分别横移约 11.734 mm 和 11.768 mm，CONTACT_FAIL。24 mm 左位候选完成开夹与高位对齐，下降时固定侧 link5 意外接触球，取消已确认，未闭合。20 mm 候选和摩擦/质量波动试验 NOT_RUN，先解决接近及闭合几何再做下一组。001.5 分段抬升、100 mm、3 秒保持和释放 NOT_RUN。无有效实际抬升，正式验收计数 0。未进入 001.2 或 PHASE-03。

## PHASE-02-RECOVERY-001 · 当前状态

平面工作台使用 D01-REV-001。双场景静止、桌面接触、外力脉冲后自由滚动及冷启动复位通过无臂诊断，整机动态净空待验。当前 **BLOCKED / 001.4.3-R**。历史和当前空世界均在 J6 控制器加载前出现启动超速。地面下移 2 mm 后，所采样的早期原生超速消失，控制器接管附近仍出现位置跳变。JTC 激活参考参数对照也未通过。所有试次无 Action 目标，未执行夹持、抬升、保持、释放或视觉。

本轮仅本地 V1 仿真与项目自有代码。GPU_PAUSED_BY_USER 持续有效。保持 V2、云端、实机、安装、外传、Git commit/push 与官方源码、夹爪几何修改权限边界。

### 实证记录

证据位于 ../outputs/VLA-DEMO-001/PHASE-02-RECOVERY-001/。A/B 的 URDF 差异是诊断初值，展开 SDF 相同，控制 YAML 相同。旧世界重力 −9.8，含 RGB 模型；当前空世界 −9.81、无 RGB，均为 ODE、1 ms、500 Hz。正式对照共用原 launch 顺序 broadcaster→hand→gripper，无主动暂停。C 只启用 broadcaster，保持默认 hold_joints。

- A 历史配置，J6 首次采到超速 0.003 s、0.907274 rad/s；ROS 首帧 1.907629 rad/s。
- B 当前空世界，0.153 s 原生 2.034261 rad/s，ROS 首帧 2.746299。
- C J6 控制器未加载时，0.164 s 原生已超速。D 只恢复历史初始位置仍超速。
- E 捕获底座/地面初始约 1 mm 接触，0.171 s 收到首个接触，下一步 J6 2.034261 rad/s。短窗口未见自碰撞对，未排除其他时段或约束。
- F 将诊断地面下移 2 mm，原生采样无越速，但接管附近 ROS 差分 J3 达 −1.148378 rad/s。F2 再将 JTC 激活旧命令参考参数设为 false，J3 差分达 −6.905325 rad/s 并触发漂移保护。两组配置均未合入平面工作台。首条硬件位置写入和控制器实际参考未直接观测。
- 七组带臂实验均退出 3，无运动目标。无臂 Scene-001/002 及复位对照均退出 0，球心静止 Z=204.899 mm，最大桌面接触深度约 0.101 mm。滚动组 0.03 N、0.05 s 外力，球位移 50.749 mm、峰值角速度 7.163 rad/s。双位置的离散台面筛查最小保守净空约 5.068 mm，动态未验。

## VLA-DEMO-001 / PHASE-02 · 2026-12-01 当前状态

PHASE-02 已执行并停在 **BLOCKED · 001.4.3 启动位置控制速率**。001.1.1–001.1.4 已生成独立场景、双球和限位台，双场景无臂静止正对照通过。整机静止与动态干涉验收仍待验证。001.4.1–.2 完成原始碰撞网格和球体几何筛查；001.4.3 的全位置控制启动反馈超速，即使移除工作台和球体仍复现。已停止全部运动诊断，未发送 Action 目标。001.4.4–.7 的动态部分与 001.5.2–.7 均 NOT_RUN，001.5.1 仅完成离线受限姿态计算。未冻结验收配置，未进入 001.2 或 PHASE-03。

本轮用户授权 001.1 → 001.4 → 001.5 的本地 V1 仿真和项目自有代码。保持 GPU_PAUSED_BY_USER，V2、云连接、实机、安装、外部上传、Git commit/push 及修改官方源码/夹爪碰撞几何均未获本轮授权。所有新试验为 DIAGNOSTIC_ONLY。历史 PHASE-01 与之前授权记录保留。

## 运行记录 · 2026-12-01

开始 23:08:12 +09:00，16 逻辑 CPU，7.6 GiB 内存、可用约 6.7 GiB，2.0 GiB Swap 未用，项目盘可用 932 GiB。前置 PHASE-01 26 项通过，Gazebo 历史 1123 项通过。新编号 001.1.1–.6、001.4.1–.7、001.5.1–.7 无既有冲突。

- 001.1.1–.4 在 physics/ 建立生成器和隔离入口。初始球直径 30 mm、10 g、间距 100 mm，重力 9.81 m/s²。球面 μ=0.6，kp=100000 N/m、kd=10、max_vel=0.05 m/s、min_depth=0.1 mm，惯量 9.0×10⁻⁷ kg·m²。桌面 0.190 m，台面 220×340×50 mm，挡板高 4 mm、厚 2 mm、内边距中心约 12.198 mm。初始球心 [0.274528687, ±0.050, 0.2052] m，左为 +Y。两次完整 SDF 对照确认除了颜色之外一致。
- 001.1.5 无臂对照通过。Scene-001 与 Scene-002 都从新 Gazebo 进程启动，球心稳定于 Z=0.2048990 m，间距 100 mm，桌面最大接触深度 0.101 mm，有约 1 仿真秒时间序列。桌面真实碰撞为正对照，无挡板承托。两个完整机械臂场景均在发令前因超速停止。撞击扰动下的挡板拦截与整机冷启动复位未动态验收。
- 001.1.6 两球位按待执行轨迹离散筛查，台及挡板最小保守垂直间隙约 1.069 mm，未出现候选重叠。筛查基于三角形 AABB 和离散采样，未证明连续扫掠、自碰撞或释放后的碰撞状态。实际扫掠 NOT_RUN。
- 001.4.1 原始碰撞几何与七个安装 STL 的散列均对照官方源码，J1–J6 轴/拓扑和角度范围一致。初始状态配置由项目复制件设置，未改网格或碰撞结构。J6 轴为其局部 +Z，原点 [0,0.018821,0.052035] m，RPY [-1.5708,-1.5708,0]，范围 0–1.5 rad、速度 0.6 rad/s，模型 effort 0.3 N·m。
- 001.4.2 30 mm 球的候选接触 J6≈0.49443 rad。此姿态两接触方向偏离对置约 28.56°，以两侧 μ=0.2 估算的简化对置容限为 22.62°，提示球可能被推出。静态 26/24/20 mm 对照约 26.13°/19.35°/17.37°。20/24 mm 仅几何候选，实际场景双球均仍为 30 mm。
- 001.4.3 历史双 JTC 配置再用，位置接口归属检查在空世界成功进入监测环。无台、无球、无运动目标，Gazebo 原生 J6 在仿真 0.302 s 报 2.756827 rad/s，0.602 s 报 2.758416，0.903 s 报 -2.727429，ROS2 同样达到 2.758416。完整场景回报亦超速。尝试改变静态起始姿态、控制更新 100→1000 Hz、物理步长 1→0.5 ms；均未通过。ODE world 求解器出现 LCP 错误和非有限反馈或退出。已定位到启动控制/模型动力学范围，首个触发机制待确定。历史只读插件没有启用被动控制。
- 001.4.4–.7 未发出接近、闭合或取消目标。目标姿态仅静态；速度、质量、摩擦和接触单变量夹持对照 NOT_RUN。两球质量仍 10 g，μ 仍 0.6，kp 仍 100000。真实双侧夹持、悬空持物均无本轮证据。
- 001.5.1 独立数值 IK 使用固定 yaw、roll、总俯仰和水平位置，计算 10、30、50、100、105 mm 位移候选与限位；场景脚本存了 10/30/50/105 mm 候选。MoveIt/MTC 在线路径、速度、轨迹执行与碰撞未验。001.5.2–.7 未执行，无球体实际抬升或释放；100 mm 合格计时为 0 秒，未冻结配置。
- CPU/内存以实际采样为准。两次无臂探针耗时约 3.21/3.37 壁钟秒，CPU 42%/44%，峰值 RSS 171572/171636 KiB。Scene-002 原始采集中覆盖约 1.05 仿真秒。节点初始化也计入壁钟。资源与 gzserver 快照见各试次 resources.log、processes.log。
- 启动首轮传感器 ROS 名重复导致 gzserver 段错误。修复命名后遇端口占用，入口改为新本地端口。两个早期无臂批次的旧清理等待由工具中断。新入口使用独立进程组及有界清理。


# VLA-DEMO-001 / PHASE-01 · 实验归档与复用审计

2026-12-01。本轮编号 PHASE-01.1–PHASE-01.7，执行档案阅读、技术决策归档、环境盘点、源码与历史证据审计、排程、档案同步及校验。未开展新物理试验。VLA-DEMO-001.1–001.12 编号保留，均未执行。项目证据见 [文件结构](FILE_STRUCTURE.md)。

## 复用模块

路径基准为 G=`~/gazebo_learning/roarm_m3_sim`（本地 Gazebo 实验工程，无独立 Git）、R=`~/roarm_ws`（ROS2 本地检出）、V=`~/roarm_ws/vla_project`（本地 VLA 工程）、W=`~/lerobot_waveshare`（Waveshare 固定检出）。表内已验证为历史验收，经本轮复核清单与源码；当前运行状态需后续实测。

| 模块 | 路径与来源 | 实验编号 | 历史通过 | 待验证 | 复用与最小适配 | 风险 |
| --- | --- | --- | --- | --- | --- | --- |
| 定时 J6 | G/`config/ros2_controllers_sim009.yaml`、G/`scripts/sim_action.py`、G/`scripts/sim009.py` | GZ-FAST-009.1、.9–.11 | 约 0.84→0.06 rad，5.17 仿真秒，518 样本峰值 0.22759 rad/s，拒绝 2.094 rad；MOCK 与回放 | 双球接触时速度、取消与误差 | 可复用计算和反馈，统一 Demo J6 Action 与模型 | 仅设 URDF 速度字段不足；被动 J6 超限且速度 NaN |
| MoveIt2 关节规划 | G/`launch/roarm_moveit.launch.py`、G/`config/roarm_m3.srdf`、G/`scripts/verify_moveit.py` | DEMO-D00 所引现有 Gazebo/MoveIt 证据 | MoveGroup/OMPL 关节轨迹执行，RViz 连接 | 5DOF 受限姿态 IK、100 mm 抬升路径、用户 RViz 执行 | 复用规划入口；同步模型、碰撞体和控制映射 | 固定旧路径、双 controller_manager 或工作台碰撞 |
| RGB 采集 | G/`worlds/roarm_grasp.world`、G/`worlds/roarm_sim009.world`、G/`scripts/capture_sim.py` | GZ-FAST-009.7–.8、DEMO-D00 | RGB8 320×240，约 15 仿真 FPS；图像与状态采集 | 官方安装尺寸、双球可见性、CameraInfo 与 TF | 复用主题消费、RGB/BGR 转换，适配相机与标定 | 视线遮挡、时钟及姿态误差 |
| 红色 HSV | G/`scripts/capture_sim.py` | DEMO-D00 所引 Gazebo 红色视觉证据 | 红色双区间；历史检测目标为单方块 | 红蓝球分割、球心拟合和三维误差 | 可复用红色掩膜；添加蓝色、轮廓筛选、几何定位和拒绝规则 | 高光、背景同色、遮挡 |
| 几何与接触 | G/`scripts/inspect_jaws.py`、G/`scripts/jaw_workspace.py`、G/`scripts/grasp_trial.py`、G/`scripts/verify_grasp.py`、G/`scripts/grasp_fixtures.py` | GZ-FAST-009.2–.6 | STL 变换/扫掠分析与双侧接触采集；碰撞垫下桌面 0.75 秒窗口 74 帧双侧接触 | 原始夹爪夹球、悬空持物与释放 | 适配球体及挡板，复用分析和传感器逻辑；旧碰撞垫不纳入 D02 | 双侧接触可伴随桌面托举；闭合侧推或穿透 |
| LeRobot v2.1 | G/`scripts/export_sim_lerobot.py`、G/`records/SIMULATION_DATA_009.md`、W/`lerobot/common/datasets/lerobot_dataset.py` | GZ-FAST-009.7–.11 | create/add_frame/save_episode、读回，158 帧、两 episode、10 Hz、MOCK 和回放 | 双球成功样本、真实采集、正式训练资格 | 可复用数据接口；适配任务、元数据、采样与来源标签 | 仿真样本不能升级为真实训练数据；不同 LeRobot 版本勿混用 |
| VLA 观测与动作安全 | V/`app/observation.py`、`app/route_c.py`、`app/control.py`、`app/transport.py`、`scripts/route_c_gazebo.py` | VLA-DEV-011.1–.10、DAY-02.03/.05 | HWC RGB、6/12D 契约、来源/单位/序号/TTL，CPU Tokenizer/预处理，MOCK FIFO 与两路在途取消 | Demo 视觉接入、完整新场景与真实策略绑定 | 复用观测、门控及取消逻辑，V1 在 ROS Action 映射适配 | 仿真/壁钟混用、旧队列、真实入口门控与统计缺失 |
| 官方 MTC | R/`src/roarm_main/roarm_moveit_mtc_demo/src/pick_place_task.cpp`、`launch/demo.launch.py`，框架 R/`src/roarm_else/moveit_task_constructor` | DEMO-D00 / PHASE-01 静态审计 | 源码有接近、抓取姿态生成、IK、规划场景 attach/detach、抬升和撤离；本地安装索引有 MTC | 原结构双球任务规划与实际执行 | 复用阶段设计；统一目标、碰撞许可和控制映射。在 Gazebo 保持物理独立 | 规划场景 attach 仅作碰撞建模；不可当作持物实测 |
| Action 映射 | R/`src/roarm_main/roarm_moveit/config/roarm_m3/moveit_controllers.yaml`、R/`src/roarm_main/roarm_moveit_cmd/src/setgrippercmd.cpp`、G/`config/moveit_controllers.yaml`、G/`config/ros2_controllers_sim009.yaml` | GZ-FAST-009.1、PHASE-01 静态审计 | 旧端点 `/gripper_controller/gripper_cmd` 是单位置/最大 effort；009 `/gripper_controller/follow_joint_trajectory` 明确 joint_names、弧度、时间与速度 | 用同名控制器正确映射 MoveIt/MTC 开合和确认取消 | 需项目自有配置或执行适配，唯一 J6 命令源 | 两种 Action 不可互换；轨迹结果不等于物理夹持成功 |
| π0 与远程证据 | V/`models/pi0_old_8f50aac/`、V/`scripts/raw_pi0_probe.py`、W/`lerobot/common/policies/pi0/modeling_pi0.py` | DAY-02.04.1–.9、VLA-DEV-011 | 历史五轮实际 CUDA/SSH，合成 float32 [1,50,32] 有限；本轮本地权重 SHA256 一致 | 双球真实仿真观测对应的仿真策略、六关节动作绑定、当前云状态 | V1 复用接口经验；V2 待授权 | 合成输出没有已批准的 RoArm 语义，禁止任意裁切执行 |

历史稳定夹持、抬升和持物尚未成功。GZ-FAST-009.4 仅约 0.0031 mm、保持 0 秒，试验退出 3；另一组无双侧接触，未进入抬升。失败记录保持有效。历史 30 mm 与 10 次、20 次验收候选为 SUPERSEDED，现行标准见 ACCEPTANCE.md。

## 当前环境基线与阻塞

- Ubuntu 22.04.5 LTS，WSL2 6.18.58.1，i5-12500H、16 逻辑 CPU；内存 7.6 GiB、可用 6.7 GiB，Swap 2.0 GiB、已用 0，项目磁盘 ext4 可用约 932 GiB。
- ROS2 Humble，Gazebo Classic 11.10.2、gazebo_ros2_control 0.4.10、MoveIt2 2.5.10、controller_manager 2.54.4、joint_trajectory_controller 2.54.1、RViz2 11.2.30。MTC 在本地 overlay 有索引与可执行文件，运行未测。
- Python 3.10.12。系统 OpenCV 4.5.4 可导入；ENV-002 OpenCV 5.1.0 可导入，LeRobot 包 0.1.0（数据格式 v2.1），Torch 2.7.1+cpu、PyAV 17.1.0。smolvla ENV-003 当前未找到 cv2 或 LeRobot。Waveshare 和 BtbN FFmpeg 均列出 libsvtav1，系统 4.4.2 列出 libaom-av1。
- 进程快照未匹配受查 Gazebo、RViz2、ROS2 或项目进程。现有项目模型和设备代码只做静态检查。BLOCKED：官方相机精确安装参数在本地受查 M3 配置中未核对到；录屏前须确认 OBS 可用（Ubuntu PATH/dpkg 及两个常见 Windows 安装目录未发现）。这两项不阻塞 PHASE-02 的物理工作台设计。
- π0 本地权重 14,005,620,648 字节，完整 SHA256 与本地历史值一致。本轮未加载模型。当前云端状态未复核。
- 三个 checkout 的前后 Git 记录一致。roarm_ws 的官方跟踪源码相对 HEAD 无差异，既有未跟踪产物及 package.xml.bak 保留。Gazebo 目录无 Git，使用 1123 项既有 SHA256 验证。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

[验收与复用基线](../outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md#official-007-close--2026-12-02--用户独立验收) · [OFFICIAL-008 候选计划](../outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。此前暂停点仍作为历史记录。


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

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。 三轮 Mock 抓放与重置、GUI 取消及恢复、回归和失败证据按原实验证据存档。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](../outputs/VLA-DEMO-001/DAY-CLOSE-20261203/REPORT.md)。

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

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。[收尾总览](../outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](../outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](../outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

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


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

EXP-001 Vision-Guided Pick and Place；EXP-002 Automatic Object Sorting；EXP-003 Obstacle Avoidance。前两项本轮不重跑；BUGFIX-002 仅做冒烟。EXP-003 既有最低开发验收为 Scene A 一次、Scene B 四物体分别通过、Scene C 拒绝/复位及 Stop/Reset 通过；不能推断首轮成功率。详见归档 ARCHIVE-REPORT.txt 与 BUGFIX-002 原报告。
