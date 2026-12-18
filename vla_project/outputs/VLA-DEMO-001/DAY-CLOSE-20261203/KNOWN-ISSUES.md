# DAY-CLOSE-20261203 · 未解决事项

1. OFFICIAL-009-ERR-XY-001 为 OPEN / NOT_RESOLVED。任务级成功与精确放置分开验收。
2. 既有 RViz、MoveGroup 及一次 ros2_control_node 关停异常保留原日志。
3. 私有 ROS 路由仍可由同域客户端发现，现有接口隔离缺少 DDS 身份授权。
4. MTC 原生阶段反馈不足，面板阶段信息根据控制器目标及阶段顺序推断。
5. FCL 净空与碰撞结果为离散采样，连续碰撞安全尚未证明。
6. MoveIt Planning Scene 与 Mock Controller 验证范围为场景抓放与模拟关节执行。
   真实摩擦夹持、滚动稳定性与实体负载能力未验证。历史 Gazebo 失败结论保留。

本轮仅归档，以上问题均未进入修复。
