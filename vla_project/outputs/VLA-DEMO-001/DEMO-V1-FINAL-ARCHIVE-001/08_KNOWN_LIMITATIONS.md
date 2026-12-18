# 已知局限

- 当前为 SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。真实夹持、摩擦、负载、标定误差及长期稳定性仍待验证。Gazebo 物理夹持研究维持暂停。
- Scene B 的 1 mm 附加净空与当前碰撞模型仅适用于 Mock。仿真放置 XY 误差与安全参数不可直接转用于实机。
- BUGFIX-002 保留 58 次非预期规划或审计失败、一次视觉预检失败及七次预期 Scene C 拒绝。有限重规划没有全成功保证。
- MoveGroup/RViz 关停仍可能异常退出。关停返回码和 ROS 图清理状态需分别判读。
- 自然语言使用颜色、形状与意图规则。π0 的历史云端推理独立于 Demo V1，本演示没有 VLA 模型控制。

[故障和退出证据](../DEMO-V1-BUGFIX-002/REPORT.md) · [Gazebo](../../../demo/physics/README.md) · [V2 交接](11_DEMO_V2_HANDOVER.md)
