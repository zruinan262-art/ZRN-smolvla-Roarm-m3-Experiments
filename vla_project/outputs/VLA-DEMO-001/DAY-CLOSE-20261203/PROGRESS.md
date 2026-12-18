# DAY-CLOSE-20261203 · 学习与实验进度

| 项目 | 当前状态 |
| --- | --- |
| OFFICIAL-007 | COMPLETED / USER_VERIFIED |
| OFFICIAL-008 | COMPLETED / USER_VERIFIED |
| OFFICIAL-009.1–.6 | COMPLETED |
| OFFICIAL-009.7 | 程序验收通过，完整抓放用户视觉确认待明确反馈 |
| OFFICIAL-009-UI-001.1–.7 | COMPLETED，保留本机 Mock 验证限制 |
| OFFICIAL-009-UI-001.8 | WAITING_USER_VERIFICATION |
| OFFICIAL-009-B | NOT_RUN |
| OFFICIAL-009-ERR-XY-001 | OPEN / NOT_RESOLVED |
| 项目 / GPU | PAUSED_BY_USER / GPU_PAUSED_BY_USER |

## HUM-029 系列 · 已讲解理论

- Displays 管理 RViz 场景显示。Motion Planning 用于常规规划请求，
  Motion Planning Tasks 用于 MTC 阶段树与候选解预览。
- Plan 生成轨迹。普通 Execute 执行现有计划，Plan & Execute 合并两步。
  MTC Exec 对选中的任务解请求执行。在 RoArm Task Control 的布局下由
  Start Task 执行已筛选的完整任务。
- Planning Group 选择规划的关节组。Start State 与 Goal State 是规划的
  起点和目标。Velocity Scaling、Acceleration Scaling 作用于规划请求的
  速度与加速度限制，仍需核对模式和模型中的实际限制。
- Cartesian Path 约束末端按笛卡尔路径规划，需验证 IK、碰撞和采样。
- RViz2 Panel 通过异步服务与独立状态机通信。Plan、Check Safety、Start
  分开，状态或场景变更后复核。ROS2 Action 取消要核对接受、最终状态、
  控制目标和停止采样。

以上为理论学习记录。开发测试与用户实操分开登记。未完成的 HUM-029 实操
保持待验证，未登记通过。
