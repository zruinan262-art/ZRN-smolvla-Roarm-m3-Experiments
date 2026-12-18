# 本机只读收尾

见 verification/environment.log。2026-12-04 15:08:13 KST，WSL2 Linux
6.18.58.1-microsoft-standard-WSL2。检查时内存 7.6 GiB、已用 610 MiB、
可用 6.8 GiB，Swap 0/2.0 GiB。工作区文件系统 1007 GiB、可用 930 GiB。

主机进程核对未发现 RViz2、MoveGroup、ros2_control_node、任务管理器、
渲染器、检测器、定位器、真值审计器、ROS launch 或 CLI daemon 的匹配进程。
域 98、99、100、101 的短时本机探针未发现其他节点、业务服务或 Action；
所见话题只有探针的 /parameter_events 和 /rosout。四个域的 daemon status
均报告未运行。无可读取 Action 服务端，目标状态标记 UNKNOWN。
探针仅执行发现和状态读取，退出后自销毁；没有发送运动、取消或进程信号。
没有连接云端 GPU。Git 只读输出保存在 verification/git.log。
