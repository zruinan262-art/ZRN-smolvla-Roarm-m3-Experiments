# DAY-CLOSE-20261203 · 环境

只读快照为 2026-12-03 Asia/Seoul。域 91–94 的复核均退出 0，无 Action
或 Action 状态发布主题。域 91、92 仅显示 ROS CLI 发现守护进程。
主机进程复核未见 MoveGroup、RViz2、Mock 控制器、任务管理器或记录器。
在本次观察窗口内未发现本轮活动执行目标。

发现守护进程 PID 21565（域 91）、23702（域 92），以及历史域 81 的 18715
和域 89 的 18972。均为 CLI 发现缓存，可保留；若用户以后需要清理，可在
相应域专门停止 daemon。此次未停止进程。

首次 Action CLI 命令参数不适用于当前 Humble，进程探针也有 Python 字面量
错误。保留 environment-check.log，修正后以 environment-recheck.log 与
daemon-processes.log 为准。查询节点只参与本机图谱发现。

Ubuntu 22.04.5 LTS、ROS 2 Humble、MoveIt 2.5.10、MTC 0.1.3、RViz2 11.2.30、
Qt 5.15.3、pluginlib 5.1.5、controller_manager 2.54.4。保留现有 UI 发布
构建及其两个二进制哈希，版本和既有构建退出码见 local-environment.log。
源码 Git HEAD b792457287f35d6eac350dbf54348cb9af5428f8，ros2-humble 对
远端跟踪分支领先 1 个既有提交。官方跟踪源码无差异。
工作区磁盘剩余 931 GiB，UI 实验目录约 31 MiB。未启动或重编实验环境。
