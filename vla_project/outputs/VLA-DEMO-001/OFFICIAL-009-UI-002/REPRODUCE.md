# OFFICIAL-009-UI-002 复现

在已有 WSL ROS 2 Humble 环境下：

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
ui="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002"
(cd "$ui/workspace" && CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base log build --packages-select roarm_task_control --executor sequential)
bash "$ui/run-matrix.bash"
```

开发入口打印 PID 和 matrix-* 目录，console.log 记录实际 run-* 证据目录，
status 文件给出结束状态。T01–T14 通过五按钮对应的服务与选择服务驱动。
截图来自当次 RViz。用户亲自点击的独立验收参照 USER-GUIDE.md。

```bash
source /opt/ros/humble/setup.bash
python3 "$ui/review_matrix.py" /path/to/run-directory
(cd "$ui" && sha256sum -c SHA256SUMS)
```

场景版本、初始模型及执行授权保存在 task-N/target.txt、events.log 和 CDR。
矩阵复核从实际运行反馈读取 Action 及 FK，脱离 ROS 图运行。
