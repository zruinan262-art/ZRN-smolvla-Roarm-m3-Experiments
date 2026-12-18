# 最终验收清单

SYNTHETIC_RENDERED_RGB · MOCK_KINEMATIC_EXECUTION

| 验收项 | 开发结果 | 证据 |
|---|---|---|
| EXP-001 红柱英文、蓝球中文，视觉定位、抓放、回 Home | DEVELOPMENT_VERIFIED | run-5B8yuO |
| 红柱夹爪中线、实际闭合和附着稳定 | DEVELOPMENT_VERIFIED | evidence/grasp-comparison.json |
| 单套实时机器人和物体、选中轨迹、标记清理 | DEVELOPMENT_VERIFIED | evidence/after-attached-lift.png、after-scene-b.png、PlanningScene CDR |
| EXP-002 双布局、双语、颜色和四个独立槽位 | DEVELOPMENT_VERIFIED | run-EzwdJq、run-hHc13a、evidence/final-slots.json |
| EXP-003 A 正常抓放 | DEVELOPMENT_VERIFIED | run-IuB9Hz/task-2 |
| EXP-003 B 直连实碰、替代路径和独立检查 | DEVELOPMENT_VERIFIED | run-QcIpHG/task-3 |
| EXP-003 C 拒绝、显式复位 | DEVELOPMENT_VERIFIED | run-FwDnus |
| 队列 Stop、活动时切换拒绝、旧 Start 拒绝、Reset | DEVELOPMENT_VERIFIED | run-KHy8NX |
| 三实验切换、旧授权拒绝且零运动 | DEVELOPMENT_VERIFIED | run-k8S70F |
| 稳定版、扩展版、官方历史证据与 Git | DEVELOPMENT_VERIFIED | evidence/*-after.log、OFFICIAL-*-check.log |
| 执行后 ROS 图 | DEVELOPMENT_VERIFIED | evidence/final-graph.log |
| 部分上游关停异常、无界面反馈 | BLOCKED | REPORT.md、process-exits.tsv |
| 用户亲自操作三个实验和视频录制 | PENDING_USER_ACCEPTANCE | USER-GUIDE.md |

功能测试通过与子进程退出码分别记录。每个正常结束的测试会话
包含 `development-exit`、`process-exits.tsv` 和 `graph-after.log`。
