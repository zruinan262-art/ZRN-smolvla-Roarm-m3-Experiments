# 本机环境只读检查 · 2026-12-04 KST

WSL2 内核 6.18.58.1-microsoft-standard-WSL2，ROS 2 Humble。可用内存
6.8 GiB / 总计 7.6 GiB，交换区 2.0 GiB 未用；工作区磁盘可用约 931 GiB，
已用 3%。检查时主机 ps 未发现 RViz2、MoveGroup、ros2_control_node、任务管理器、
ROS launch、Gazebo 或 ROS CLI daemon。

域 91、95、96、97 的本机 discovery 只出现各查询自身的临时 /_ros2cli 节点、
/parameter_events 和 /rosout，未发现实验节点或 Action 服务、状态话题。
活动目标未发现可查询的服务端，其实际目标状态记 UNKNOWN。未使用 daemon，
未启动实验节点，未发送停止、取消或终止信号。详见 ros-discovery.log、
host-ps.json 和 host-environment.log。

Git 分支 ros2-humble，HEAD b792457，较本地 origin/ros2-humble 引用领先 1。
已跟踪文件及暂存区差异为空；项目档案在原有未跟踪目录。未提交、推送或外传。
