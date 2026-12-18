# OFFICIAL-008-CLOSE · 2026-12-02

OFFICIAL-008 = COMPLETED。OFFICIAL-008.7 = PASS / USER_VERIFIED。
以下为用户明确反馈，限定为本次独立运行的 MoveIt Planning Scene 和官方 Mock Controller。
独立运行的原始轨迹、Action 日志、UUID、执行时刻和碰撞检测数据未随反馈提供。

| 规划解 | Cost | 用户验收 |
| --- | ---: | --- |
| #1 | 19.8109 | SUSPECTED_COLLISION · RViz 预览中疑似侵入工作台 |
| #2 | 19.3543 | PASS / USER_VERIFIED |
| #3 | 21.6929 | PASS / USER_VERIFIED |
| #4 | 20.0442 | NOT_VERIFIED |
| #5 | 20.2742 | NOT_VERIFIED |
| #6 | 18.9608 | PASS / USER_VERIFIED |
| #7 | 18.9952 | PASS / USER_VERIFIED |
| #8 | 18.2808 | PASS / USER_VERIFIED |
| #9 | 19.5025 | PASS / USER_VERIFIED |
| #10 | 未记录 | NOT_VERIFIED |

完整规划 10 条，用户已报告执行的 6 条全部成功（6/6，100%），执行验证覆盖率 6/10（60%）。
#1 只有预览观察，记为 1 条疑似异常路径；其余 3 条未验证。统计范围限于本次反馈，
系统总体可靠性与全部规划解的安全性尚未验证。

- #1 预览中夹爪疑似进入绿色工作台。实际轨迹和碰撞数据尚未证实。暂不直接执行
  该历史路径。后续检查视觉和碰撞网格、Planning Scene、允许碰撞矩阵、插值与净空。
- #6 用户确认抓取、抬升、转移及放置成功，放置后开爪、向上撤离并返回初始位置，
  未观察到明显的平台侵入。最小净空和撤离位移未测量。
- #2、#3、#7、#8、#9 用户确认完整执行成功，撤离方向与净空未测量。
- 解编号只在当前任务内有效。Codex 原自动运行的 CDR 与本次用户规划属不同会话；
  后续即使生成同编号也不构成历史路径证据或安全筛选条件。

## 冻结基线

RoArm-M3-S，waveshareteam/roarm_ws，ros2-humble，
固定提交 `40dbd84b553695212fab713e8465f817ba95454d`。
官方 Mock Controller、MTC、IKFast、OMPL RRTConnect 与 CartesianPath。
桌体 400×500×100 mm、台面 Z=150 mm。圆柱直径 20 mm、高 50 mm。
world 中初始中心 (300, 0, 175) mm，名义放置中心 (200, 200, 175.1) mm，
官方放置偏移 0.1 mm。沿用原始 [YAML](../OFFICIAL-008/tabletop_z150.yaml)、
[launch](../OFFICIAL-008/tabletop.launch.py) 和 [标准复现步骤](../OFFICIAL-008/REPRODUCE.md)。

原实验的 Gazebo 物理夹持失败、官方首轮控制器超时、move_group 关停 -11、
自动运行放置 XY 偏差约 33.7 mm、全路径最小净空未测量等问题保留。
