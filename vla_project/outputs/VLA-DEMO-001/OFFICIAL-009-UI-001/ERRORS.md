# OFFICIAL-009-UI-001 · 故障和证据边界

- 初版启动在控制器 spawner 完成之前报 hand_controller inactive。新增启动预检
  轮询。第一轮证据为 official009-ui-run-bpKWiA。
- 初次实际点击原 Motion Planning 的 Plan & Execute，计划代理拒绝执行请求，
  RViz 随后出现 -11。归档 original run official009-ui-run-4jIN32。
  后续项目面板禁用原执行按钮，后端拒绝策略继续有效。
- MoveGroup 退出 -11 属既有问题，独立记录。附着状态无法通过安全筛选归位时，
  Reset 保持错误状态，现场由用户退出并重启本机 Mock。无物理系统操作。
- 原 OFFICIAL-009-ERR-XY-001 保持未解决。继续记录每轮放置误差。
- 最近用户证据程序通过；其原始目录保留。视觉验收结果须由用户明确反馈。
- 在同一会话第二次执行时，旧记录器收到了 Action status 的 transient-local
  历史任务和 Reset 目标，冻结 FK 因收到 15 个手臂结果、7 个夹爪结果与 3 个
  MTC 结果拒绝。第二次任务 Action 本身成功。适配观察器按 goal_info.stamp
  过滤本次记录器启动前的目标，原始失败日志保留，复验另用新任务目录。
- 编译曾因 ROS BoundedVector 与 std::vector 直接比较失败，显式构造比较向量后
  隔离构建成功。原错误及退出 2 保留。
- 早期负例验证器误读 transient-local 的旧 ERROR 状态，重试等待逻辑后发布版
  stale、inactive、no-safe、missing 均退出 0。
- 退出检查发现 RViz 与 MoveGroup 偶发 -11；另一次 ros2_control_node 在关停出现 -11。
  图谱复查区分关停退出码与任务结果。未宣称修复底层退出异常。
