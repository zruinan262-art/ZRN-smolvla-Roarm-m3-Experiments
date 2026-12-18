# ROS 与进程隔离

本机 WSL2 / ROS 2 Humble。球体独立 colcon overlay 仅在其启动脚本所在进程中加载，
采用官方 RoArm-M3 运动学与 FakeSystem Mock 控制器。圆柱用户进程 PID 719
及其子进程使用 ROS 域 91，球体使用独立域 95，均限制本机 ROS 通信。
本实验未启动 Gazebo 或连接硬件。

graph-initial-91.log 检出圆柱域 Action 与服务，graph-initial-95.log 为空。
user-domain91-host-graph.log 和 user-domain91-host-state.log 通过主机只读核对，
圆柱管理器当时报告 READY、home、控制器激活。直接订阅旧 Action 状态主题超时，
未独立取得旧目标 ID；此前场景重置证据显示已进入 READY。域隔离按实际探测和启动
环境验证，未对用户会话发送目标或信号。

各球体会话保留 graph-before.log、graph-active.log 及正常关停后的 graph-after.log。
启动锁覆盖所选域，启动前空域检查覆盖节点、Action、服务。会话内启用一个
MoveGroup，以及本域控制器、任务管理器、规划代理与独立 RViz。私有 MTC、手臂和
夹爪 Action 在本域验收，其实际返回值及 Mock 控制器日志保存在对应独立会话。
现有 DDS 身份与权限隔离议题仍然开放。
