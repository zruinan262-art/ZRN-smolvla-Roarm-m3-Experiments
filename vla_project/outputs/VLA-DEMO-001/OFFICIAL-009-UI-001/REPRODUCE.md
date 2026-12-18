# 本机启动与实验复核

使用 OFFICIAL-009-A 已构建的官方基础环境。若需从项目源码重新构建，按顺序运行：

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
ui="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001"
cd "$ui/workspace"
CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base log build --packages-select roarm_task_control --executor sequential
```

用户首次启动见 USER-GUIDE.md。interface_tests.py 是技术验证支线，用户验收使用
真实 RViz 按钮。验证记录按 GUI 输入、ROS 服务和离线复算区分。
