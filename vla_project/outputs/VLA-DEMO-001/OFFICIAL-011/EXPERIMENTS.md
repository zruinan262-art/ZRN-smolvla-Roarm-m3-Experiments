# OFFICIAL-011 · 验证矩阵

独立 ROS 域 98，独立目录与 FakeSystem Mock。在每次独立验证前使用继承的筛选重置。
连续用例在同一场景完成两次抓放。每次 Prepare 分别取样控制器状态流及 PlanningScene，
核对准备阶段无新 MTC、臂或夹爪 Action UUID，无附着和轨迹引起的关节变化。

| 编号 | 合格证据 |
| --- | --- |
| P01–P16 | 双语完整语法、规范化、映射及无运动断言 |
| N00–N14 | 无 SAFE 直接 Start、空、歧义、否定、组合、未知、冲突及不匹配 |
| N15–N19 | 重复 Prepare、编辑后旧授权、旧场景、执行中更改、已放置目标 |
| S01–S06 | 规划停止、筛选停止、碰撞夹具、执行停止与静止、Reset 恢复、手动路径 |

`development.log` 保存 PASS/失败、实际服务响应和无运动观测。
`events.log` 记录状态机与 MTC Action UUID。每个 task 下保留候选 CDR、
筛选轨迹、目标 ID 与指令、实际反馈 FK、Action 和世界快照。
`audit.jsonl` 从相关实际轨迹复算采样间隔，验证连续放置和最终状态。

最终主证据目录 run-8f6gkz，矩阵控制目录 matrix-iUH2VT。正例 16、负例 20、
专项控制检查 6、完整抓放 8。所选候选、反馈与连续关系已逐项审计，详见 REPORT.md。
初次 GUI 启动失败 run-FONJsY，矩阵退出 1。故障、取消和拒绝均保留日志。
