# OFFICIAL-009-UI-001 · 实际试验表

| 编号 | 证据类型 | 实际结果 |
| --- | --- | --- |
| T01 | 真实 RViz 图窗 | 显示既有三窗格、三维台面和五个控制按钮，T01-panel.png、release-ready.png |
| T02 | GUI 点击 | Plan Task 生成完整候选，状态 PLANNED，无 MTC 执行请求 |
| T03 | GUI 点击 | Check Safety 进入 SAFE，当前关节与场景复核通过，无执行请求 |
| T04 | GUI 点击 | PLANNED 时 Start 灰置，点击无 Start 服务事件 |
| T05 | GUI 点击 | Start Task 完成，FeFC2u/task-1 的 Action 与 FK 均成功 |
| T06 | ROS 服务 | BvArAT 三轮 EXECUTING 中重复 Start、Reset 均拒绝 |
| T07 | ROS 服务 | BvArAT/task-7 的取消被接受，状态 5 / MoveIt -7，无活动目标，250 ms 两次采样保持静止 |
| T08 | ROS 服务 | BvArAT/reset-8 从 STOPPED 恢复 home、夹爪 close 和场景，返回 READY |
| T09 | ROS 服务 | 修改圆柱位置后旧解在 Start 时被拦截，场景变化错误，无任务 Action |
| T10 | GUI / ROS 服务 | GUI Reset 及服务 Reset 均实际发生；服务驱动的各轮完成后重新准备并执行 |
| T11 | ROS 服务 | BvArAT 连续三轮完整抓放与 Reset，test-repeat.log 与 action/FK 证据 |
| T12 | GUI + 图谱探测 | 原 Motion Planning Plan & Execute 的 GUI 请求被代理拒绝；MTC 及通用执行公共路由均无服务端 |
| T13 | ROS 服务 / 离线 | Mock 控制器停用、无合格解、缺失证据路径和重复 Start 各有实际拒绝日志 |
| T14 | 实际 GUI 关闭 / 图谱探测 | 域 92 关闭窗口并点击 Discard 后图谱为空，管理器退出。RViz/MoveGroup 出现关停 -11 |

域 92 负例测试器在几个子用例把重置后短暂读取到的旧 ERROR 状态当成新错误，
曾退出 1。events.log 保留实际拒绝和随后 READY 的时间线。测试器改用本次等待的
状态基线判别旧错误。发布构建另做复验。

## 域 92 三轮开发验收

| 任务 | 抬升 mm | 撤离 mm | 采样最小净空 mm | 放置 XY 误差 mm | 任务结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| task-1 | 30.01034 | 30.01062 | 3.30168 | 18.29430 | 4 / 1 |
| task-3 | 30.01029 | 30.01072 | 4.37762 | 27.54534 | 4 / 1 |
| task-5 | 30.01034 | 30.01062 | 5.39051 | 18.29430 | 4 / 1 |

每轮 7 次手臂和 3 次夹爪 Action 成功，home_ok=true，分别回到 READY。
相邻任务之间恢复圆柱及台面和 home/close。以上为开发服务接口验证，
用户点击验收未进行。全程为本地 Mock 离散验收。

## 发布构建与实际按钮

域 93 的 cycle、stale、inactive、no-safe、missing、stop-attached 测试均退出 0。
cycle 保存 GUI 截图，同时使用 ROS 服务驱动规划、检查、执行及重置。
在 lift object 活动时使用 X11 向实际 RViz Stop Task 按钮发送点击。
用户未参与本开发测试。MTC UUID dc4bf7aaf0f2b7c9842e21c64c47cdca，
取消被接受，控制器两路取消响应均为 0，任务最终状态 5 / PREEMPTED (-7)。
250 ms 两次停车采样一致，活动 Action 为零，停止后 Start 被拒绝。
记录器保存 34 条控制器反馈。官方 MTC 执行能力未发布阶段反馈，
面板 Current Stage 由激活的控制器目标和选中解阶段顺序推断。

reset-11 从附着状态恢复。附着恢复轨迹采样净空 6.02767 mm，Action 4 / 1。
归位过程保留附着几何，上移后规划回 home 并解除附着，恢复初始台面、圆柱
和基准 ACM。完成后校验 home/close、几何、姿态、无附件和活动目标，返回 READY。

域 94 最终布局实际显示五按钮并到 READY。该会话只用于截图，
使用自身 launch 的 SIGINT 正常请求关闭。首次图谱复核发现窗口仍在，
后续验证域 94 没有节点。没有向用户会话发出关停信号。
