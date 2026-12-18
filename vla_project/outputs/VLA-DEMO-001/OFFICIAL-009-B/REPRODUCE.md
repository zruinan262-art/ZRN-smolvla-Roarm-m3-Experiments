# OFFICIAL-009-B · 复现

用户独立操作见 USER-GUIDE.md。以下命令从本机 WSL 图形终端执行。

```bash
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
sphere="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B"
(cd "$sphere/workspace" && CMAKE_BUILD_PARALLEL_LEVEL=2 colcon --log-base log build --packages-select roarm_task_control --executor sequential)

# 独立开发首轮
ROARM_SPHERE_TEST=cycle bash "$sphere/start.bash"
# 新会话中的三轮复验，每轮重新规划并在完成后重置
ROARM_SPHERE_TEST=repeat bash "$sphere/start.bash"
# 若命令执行环境限制连续时长，保留中断目录，并逐次运行 cycle 补足复验。
# 软件取消及重置复核
ROARM_SPHERE_TEST=stop bash "$sphere/start.bash"

# 将实测会话目录传给只读审计器
python3 "$sphere/review_runs.py" "$sphere/run-xoRmdB" "$sphere/run-81fadF" "$sphere/run-HO4Ap6"
# 校验随实验保留的独立清单
(cd "$sphere" && sha256sum -c SHA256SUMS)
```

每次启动创建新证据目录，由 start.bash 打印。独立域在会话开始前检查节点、
Action 和服务；开发驱动在执行前检查私有 MTC 和控制器 Action，关停后复查空域。
开发模式以面板所用服务驱动任务，用户验收由用户亲自在 RViz 点击五按钮。

原始 XY 偏差、关停异常和 DDS 权限议题仍在原编号下跟踪。正式 A/B 五次对五次延期。
