# OFFICIAL-010 复现

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
multi="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-010"
(cd "$multi/workspace" && CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base log build --packages-select roarm_task_control --executor sequential)
bash "$multi/run-matrix.bash"
# 仅续测 T05–T12：bash "$multi/run-matrix.bash" continuation
# 仅复核 T07–T12：bash "$multi/run-matrix.bash" safety
```

矩阵启动打印独立控制目录及 PID。控制目录的 console.log 记录本轮 run-* 目录，
status 保留整轮进程退出码。测试由面板对应服务驱动。实际 RViz 截图在 run-* 中。
可对成功矩阵用 source /opt/ros/humble/setup.bash 后执行
python3 "$multi/audit_runs.py" /path/to/run --complete，离线核对场景及反馈。
分段时使用 --single、--continuation 或 --safety。
用户操作由 USER-GUIDE.md 的独立入口执行。开发测试碰撞探针服务仅在矩阵模式注册。
