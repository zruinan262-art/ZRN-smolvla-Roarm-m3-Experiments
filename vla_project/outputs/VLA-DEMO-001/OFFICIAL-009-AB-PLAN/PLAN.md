# OFFICIAL-009 · 圆柱体与球体抓取对照实验计划补充

OFFICIAL-009 = CANDIDATE / NOT_RUN。PAUSED_BY_USER，GPU_PAUSED_BY_USER。
本次仅归档。编号检查覆盖现有项目 Markdown 及本地 Git 历史，未发现 A/B 编号冲突。

OFFICIAL-009-A 是圆柱体安全路径优化分组，沿用原计划的 OFFICIAL-009.1–.7，
编号、任务和验收顺序均保留。先完成 A，再进行 OFFICIAL-009-B，最后汇总两组。
OFFICIAL-008 已验收的官方圆柱体配置与记录继续作为冻结基线。
[原安全路径计划](../OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md) ·
[OFFICIAL-008 验收与冻结基线](../OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md)。

## 几何参数与共同条件

| 参数 | OFFICIAL-009-A | OFFICIAL-009-B |
| --- | --- | --- |
| 形状 | 官方圆柱体 | 球体 |
| 尺寸 | 直径 20 mm、高 50 mm | 直径 20 mm、半径 10 mm |
| world 初始中心（m） | (0.3, 0, 0.175) | (0.3, 0, 0.160) |
| 初始底面 Z（m） | 0.150 | 0.150 |
| 名义放置 XY（m） | (0.2, 0.2) | (0.2, 0.2) |

共同使用 RoArm-M3-S、400×500×100 mm 工作台、Z=0.15 m 台面、官方
MoveIt Mock 控制器、官方 MTC 框架、30 mm 世界 Z 向抬升目标，以及相同的
碰撞检查和安全路径筛选原则。放置后依次松爪、解除附着、向上撤离、回 home。
按圆柱半高或球体半径将底面目标换算为中心 Z，采用相同的官方 0.1 mm
放置偏移时，两组名义放置中心 Z 分别为 0.1751 m 和 0.1601 m。
装载、释放与测量沿用 world 坐标。按当次实际轨迹和约束筛选解。

## 固定版本源码核对

以 Waveshare ros2-humble 固定提交 `40dbd84b553695212fab713e8465f817ba95454d` 为依据。

- `roarm_moveit_mtc_demo/src/pick_place_task.cpp` 的 `createObject` 固定使用
  `SolidPrimitive::CYLINDER`，尺寸数组为 [高度, 半径]，底面 Z 加半高得到中心。
  放置目标同样按尺寸数组首项的一半加上放置偏移。原版 YAML 改尺寸仍会生成圆柱。
- 球体应在项目自有独立实现中使用 `SolidPrimitive::SPHERE`，只传一个半径
  `dimensions[SPHERE_RADIUS] = 0.010` m，并按半径计算抓放中心 Z。
  对象坐标和类型须通过实际 Planning Scene 消息核验。官方跟踪源码保持原样。
- 官方任务的 `GenerateGraspPose` 在物体坐标系按 15° 绕默认 Z 轴采样，
  `ComputeIK` 用官方 `hand_tcp` 抓取偏置。形状更换后须验证球体候选姿态、
  IK、夹爪与台面净空，登记实际采用的姿态规则。
  `GeneratePlacePose` 有 CYLINDER 和 SPHERE 分支，两者在各自分支调用
  旋转采样生成器。任务入口仍需正确创建 SPHERE 并按半径定义目标高度。

## OFFICIAL-009-B 候选任务

| 编号 | 内容 |
| --- | --- |
| OFFICIAL-009-B.1 | 球体模型与场景配置 |
| OFFICIAL-009-B.2 | 球体抓取姿态、IK 及碰撞验证 |
| OFFICIAL-009-B.3 | 完整球体抓放实验 |
| OFFICIAL-009-B.4 | 测得附着球体在 world 中的实际垂直位移，验证 30 mm |
| OFFICIAL-009-B.5 | 验证松爪及解除附着后向上撤离并回 home |
| OFFICIAL-009-B.6 | 圆柱体与球体对照实验 |
| OFFICIAL-009-B.7 | 用户独立验收 |

## 正式对照记录

建议每组预先安排 5 次独立规划与执行尝试。每次从同一组规定的初始场景和机械臂
状态开始，统一规划时间预算、尝试上限、碰撞分辨率和安全筛选标准。两组均记录
没有通过规划或筛选、因而未发执行 Action 的轮次，并标明失败阶段和原因。
发布每项成功率的分子与分母。IK 分别报告候选姿态通过比例与至少获得一个可用解
的轮次比例。完整规划成功率以该组总尝试为分母。执行报告任务级成功数与实际
发送执行 Action 的轮次，并同时报告端到端成功数与该组总尝试。保留失败样本和
因阶段未到达而无法测量的数据。

逐轮记录规划耗时、完整任务 Action 结果、实际抬升距离、最小碰撞净空、放置位置
误差、撤离路径和失败原因。抬升使用附着物中心在 world 中的 Z 差值，先确定允许
误差。净空注明采样与插值分辨率、检测范围和局限。放置误差使用实际释放中心与
各组名义目标的差值，分别报告 XY 与 Z。撤离记录解除附着后沿 world Z 的运动，
并核对回到 home。不得只统计成功样本。

## 验收范围与恢复

两种形状都在 MoveIt Planning Scene 中通过 attachObject 和 detachObject 抓放，
Mock Controller 验收仅覆盖规划与模拟关节执行。真实摩擦夹持、球体滚动稳定性和
负载承载不在对照验收范围。历史 Gazebo 球体物理夹持失败记录及结论保留。

仅在用户明确恢复后，从 OFFICIAL-009.1 开始执行圆柱主线。OFFICIAL-010 及后续
候选编号与既定路线保留。本次未启动实验、仿真、实机或云端操作。
