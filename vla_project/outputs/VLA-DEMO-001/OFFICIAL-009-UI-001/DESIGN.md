# OFFICIAL-009-UI-001 · 设计及源码审查

项目基线为 OFFICIAL-009-A 圆柱和 OFFICIAL-009.7-PREP 布局，官方固定提交
40dbd84b553695212fab713e8465f817ba95454d。安装环境 Ubuntu 22.04、
ROS 2 Humble、RViz 11.2.30、Qt 5.15.3、pluginlib 5.1.5。复用现有 MoveIt
与 MTC，通过隔离 colcon 包构建 Qt 插件和 C++ 任务管理器。

## 组件与通信

- Qt Panel 通过五个 Trigger 服务提交命令，订阅带 transient-local QoS 的状态。
  Qt 线程只处理按钮和文本刷新。独立管理器线程执行规划、逐解筛选、等待 Action。
- 管理器基于 OFFICIAL-009-A 任务和独立 FCL 验证器。保留 2 mm 阈值、
  ≤2 ms 碰撞、≤10 ms FCL 距离、原阶段 ACM、30±1 mm 抬升与撤离。
  验证阶段保存实际 CDR 及返回理由。较高 Cost 候选归档为 untested。
- 内容与执行分离。Plan 只生成候选，Check Safety 只筛选，Start 前复核控制器、
  活动 Action、场景物体及位姿、ACM、附着状态和当前关节。变动时拦截旧解。
- Start 使用单 MoveGroup 下的本地私有 MTC Action。Stop 请求取消该 MTC
  goal 及本会话专用控制器 Action，等待最终状态和活动队列清零。软件停止
  只用于 Mock，界面关闭触发整个启动组关停。
- Reset 仅允许空闲期。使用 MTC 规划回 home 及夹爪 close，复用独立安全检查。
  场景恢复通过官方 Planning Scene 接口写入圆柱与台面。若仍有已知附着圆柱，
  项目代码尝试经过筛选的上移、回 home 及解除附着，再恢复场景和夹爪；
  规划或筛选不通过时停止，保留证据。
- 每次 Plan 新建目录。记录状态、关节与场景快照、候选 CDR、选中解、Action
  ID 和最终状态。执行启动原记录器的适配副本，重映射订阅及结果服务，输出
  FK 所需原 schema。成功时使用冻结 FK 验收程序。

## 执行入口边界

禁用原 MoveGroup move/execute capabilities，保留 plan_kinematic_path 服务。
普通 MoveGroup Action 由代理接受 plan_only 请求，拒绝组合执行。
MTC /execute_task_solution 与 /execute_trajectory 公共名称不提供执行服务。
MTC 及控制器动作通道移至 /_roarm_control，手臂轨迹直接话题亦重映射。
UI 禁用 RViz 常规 Exec/Execute/Plan & Execute 按钮。状态机检查仍在服务端。
ROS 本机域和私有名称属于接口隔离，域中的其他 ROS 客户端仍能发现并尝试访问
私有路由。没有 DDS 访问控制或跨节点场景事务。

## 状态

READY → PLANNING → PLANNED → CHECKING → SAFE → EXECUTING → COMPLETED。
执行期间只允许 Stop，进入 STOPPING，动作确认取消后到 STOPPED。
空闲期 Reset 进入 RESETTING，安全归位及场景核验后回 READY。
依赖、证据、轨迹、Action 异常进入 ERROR，要求明确 Reset 或重新启动。
