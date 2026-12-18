# OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

EVIDENCE_INCOMPLETE / PAUSED_BY_USER。最新会话为 official009-ui-run-RsD3qV。五按钮均有证据，完整抓放仅 task-1 一轮，task-3 在执行中取消。最终状态 READY。

- task-1 通过 READY → PLANNING → PLANNED → CHECKING → SAFE → EXECUTING → COMPLETED。实际 FK 抬升 30.010291 mm、撤离 30.010624 mm。最小采样净空 5.39405 mm。MTC=4、MoveIt=1，手臂 7 个 status=4/error_code=0，夹爪 3 个 status=4/reached_goal=true，home_ok=true。圆柱放置 (0.208279, 0.192251, 0.175100) m，XY 偏差 11.339244 mm，终态无附着。
- reset-2 从 COMPLETED 经 RESETTING 到 READY，MTC 4/1。圆柱恢复至 (0.300, 0, 0.175) m，桌子中心 (0.300, 0, 0.100) m，无附着，home/夹爪闭合。
- task-3 规划安全通过，所选候选最小净空 5.39051 mm，候选规划 FK 抬升 30.0103 mm、撤离 30.0107 mm。执行中进入 STOPPING → STOPPED，cancel_sent=1、cancel_accepted=1，控制器取消回复 0/0，MTC=5/MoveIt=-7。手臂 3 成功、1 取消，夹爪 2 成功。程序验证 250 ms 无活动 Action，两份 CDR 关节位置完全相同，圆柱仍附着 hand_tcp。无第二轮成功 Action、运行 FK、home_ok 或完整放置终态。
- reset-4 的附着恢复 MTC 6/-4，日志记录等待 hand_controller 超时、仍 RUNNING、随后报告成功，状态进入 ERROR。reset-5 重试的两段 MTC 均为 4/1，成功回到 READY。CDR 验证圆柱及桌子恢复、无附着、home/夹爪闭合。管理器通过 ACM 和控制器检查后发出 READY。

UI-001 历史清单 691 项匹配、12 项活动文档追加。逐项核对 DAY-CLOSE-20261203/original 与旧清单一致，且它与 UI-001/original、上一轮验收快照（如存在）和现文件形成逐字节追加链。冻结源码与清单收录的历史实验证据无摘要差异。旧清单保留。见 historical-sha256-audit.log 和 historical-sync.diff。

RViz2、MoveGroup、ros2_control_node 和 task_manager 仍在运行，等待用户正常关闭。OFFICIAL-009-B.1–.7 保持 NOT_RUN。计划球体直径 20 mm、初始球心 (0.300, 0, 0.160) m、台顶 Z=0.150 m、目标 XY=(0.200, 0.200) m。无球体抓取参数或 A/B 数据。UI-002 方案已归档。GPU_PAUSED_BY_USER。

恢复点为 OFFICIAL-009-UI-001.8，待用户第二轮独立抓放完成并补齐运行证据，以及会话正常关闭。XY 偏差、异常关停、DDS 权限隔离和本次 Reset 首试超时保留。Mock 附着仅验证模拟流程，真实摩擦夹持未验证。
