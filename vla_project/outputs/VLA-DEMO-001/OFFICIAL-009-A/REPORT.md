# VLA-DEMO-001 / OFFICIAL-009-A · 圆柱体安全路径

2026-12-02，OFFICIAL-009.1–.6 完成。首次完整开发验收及三次独立场景复位复验
均通过。OFFICIAL-009.7 命令已准备，用户独立验收待完成。OFFICIAL-009-B.1–.7
保持 NOT_RUN，GPU_PAUSED_BY_USER。运行属于 MoveIt Planning Scene 与 Mock
Controller，真实摩擦夹持、负载能力和 Gazebo 接触均未验证。

## 基线、路径和规划器

使用 Waveshare ros2-humble 固定提交 40dbd84b553695212fab713e8465f817ba95454d、
RoArm-M3-S 和 OFFICIAL-008 的桌面配置。台面 Z=0.150 m，尺寸 400×500×100 mm，
圆柱高 0.050 m、半径 0.010 m、初始中心 (0.300, 0, 0.175) m，名义放置中心
(0.200, 0.200, 0.1751) m。项目修改仅在隔离工作区，固定抬升 0.030 m、
重新启用明确的 world +Z 撤离（0.030 m）并在其后回 home，加入独立采样筛选和
自动选择。原版碰撞、夹爪姿态和官方 IKFast/OMPL/CartesianPath 继续使用。
单 MoveGroup 启动包装复用官方 MoveIt launch，与官方配置兼容。源码核对和阶段
碰撞处理见 [SOURCE-AUDIT.md](SOURCE-AUDIT.md)，任务差异见 project.diff。

历史 #1、#6 的独立原始轨迹在档案中不可恢复。无法确认 #1 是否真实碰撞。
diagnostic-002 新候选 1 在 move home 的采样插值状态发生实际碰撞几何检测，
gripper_link–object 接触深度 0.0107 mm。该解仅规划并被拒绝，未执行。
这是本轮新解的夹爪–圆柱碰撞证据。诊断没有定位历史的夹爪–台面视觉侵入成因。
新解回放也发现 link5–object 净空小至约 0.0235 mm 的其他候选。

## 实测数据

| 独立场景 | MTC 完整解 | 已筛通过 / 拒绝 | 实测物体抬升（mm） | 实测 TCP 向上撤离（mm） | 采样最小净空（mm） | 释放后 XY 误差（mm） | 任务结果 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| development-002 | 10 | 1 / 0 | 30.01029 | 30.01072 | 5.39405 | 27.545 | SUCCEEDED / 1 |
| repeat-001 | 10 | 1 / 0 | 30.01034 | 30.01062 | 5.39051 | 18.294 | SUCCEEDED / 1 |
| repeat-002 | 10 | 1 / 3 | 30.01034 | 30.01072 | 5.39051 | 33.714 | SUCCEEDED / 1 |
| repeat-003 | 10 | 1 / 0 | 30.01029 | 30.01072 | 3.54705 | 27.545 | SUCCEEDED / 1 |

其他成本严格更高的候选按规则标记 SKIP，保留 CDR，未计为通过。
repeat-002 的 3 个拒绝解净空约 0.885 mm、0.0235 mm、0.0235 mm，均低于
项目冻结的 2 mm 非接触采样阈值。前三个通过路径的最小对为
gripper_link/table，阶段 approach object。repeat-003 最小对为
link5/object，阶段 move home。全路径禁止碰撞以 ≤2 ms 位置插值
及阶段边界采样检查，净空间隔 ≤10 ms。合法夹持与台面接触分开记录。
连续碰撞安全证明和实机速度限制未验证。

首轮开发验收实测圆柱中心从 (0.300000, 0, 0.175000) 到
(0.30000283, −0.00000104, 0.20501029) m，横向变化约 0.0030 mm，
姿态转角约 5.19e−6 rad。TCP 从 (0.23000432, 0.20000228, 0.17511029)
到 (0.23000719, 0.20000328, 0.20512101) m，横向变化约 0.0030 mm。
使用收到的 Mock 关节状态、官方 URDF FK 和场景附着变换，匹配控制器
Action 完成时的最近样本。不能用这些端点测量替代连续运动安全证明。

四轮均七个手臂 Action 成功、三个夹爪 Action 成功，记录附着、解除附着、
最终世界物体和 SRDF home。最终物体 Z 约 0.1751001 m，底面约在官方
0.1 mm 放置偏移。名义 XY 未改。运行结果显示不同解释放 XY 会变化，
保留历史 33.7 mm 误差，未加入额外精度开发。

## 执行与问题

- 两轮只规划诊断。首轮因原版附着瞬间数值相切被拒绝，第二轮按原 ACM
  碰撞结果区分微量合法台面接触，不扩张 ACM。诊断在保留有效和失败
  轨迹后停止。外层 launch 退出 0 是关停结果。
- development-001 发生双 MoveGroup 场景竞态，节点退出 1，外层 launch 为 0，
  harness 为 1，无执行 Action。随后仅复用官方 MoveIt 启动和单 MoveGroup。
- 首次完整开发验收与三次重复 harness 均退出 0，任务节点正常退出。
  三次重复各自启动新的 scene 与 mock 控制器，并使用独立本机域 86–88。
  成功开发轮使用域 85。两次只规划诊断使用域 83，场景竞态轮使用域 84。
- 本轮未复现控制器等待超时。双 MoveGroup 诊断关停记录 -11。
  后台 harness 的 launch 关停返回 143 后仍有本轮子进程，已按专属日志
  路径逐个 SIGINT 正常收尾确认。shutdown.log 末尾 OWNED_REMAINING []。
  原用户验收会话保留。
- 构建在项目隔离 workspace 中，命令为
  CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base log build --packages-select roarm_official009 --executor sequential。
  四次隔离构建退出 0。标准启动及独立验收命令见 [REPRODUCE.md](REPRODUCE.md)，
  实际试验运行用 `bash trial.bash development-002 85` 和
  `bash trial.bash repeat-NNN ROS域`。exit-codes.log 保存实际结果。

保存候选 CDR、逐解筛选日志、每轮控制器证据及 FK JSON、RViz 截图、源码、配置、
构建与关停日志。重现与证据校验均从 roarm_ws 根目录进行。保持原 OFFICIAL-008
配置及证据。等待用户 OFFICIAL-009.7 独立验收，未开展球体实验。
