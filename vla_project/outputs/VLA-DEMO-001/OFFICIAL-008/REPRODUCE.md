# OFFICIAL-008.7 · 用户独立验收准备

先在本机正常退出旧演示。下面按终端分两段执行，保留第一条 launch，再使用第二个终端。
两边使用同一独立本机 ROS 域，无需修改官方文件。

```bash
# 01 · 终端 1：加载已有 Ubuntu / ROS 2 Humble 工作区，选择 RoArm-M3 和本机域。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=81

# 02 · 终端 1：启动官方 Mock Controller、MoveIt 和 RViz。保持运行。
ros2 launch roarm_moveit_mtc_demo demo.launch.py
# 等待 FakeSystem 激活，hand_controller、gripper_controller、
# joint_state_broadcaster 均配置并激活，RViz 状态正常。

# 03 · 终端 2：加载同一工作区及本机域，指向通过验收的项目自有配置。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=81
trial_dir="$PWD/vla_project/outputs/VLA-DEMO-001/OFFICIAL-008"

# 04 · 终端 2：用官方原版 pick_place 加载 Z=0.15 m 的桌面配置。
ros2 launch "$trial_dir/tabletop.launch.py" scene_config:="$trial_dir/tabletop_z150.yaml"
```

05 · 等待 `Planning succeded`。在 RViz 的 **Motion Planning Tasks** 点击最
新 `pick_place_task` 根任务，选择右侧一条完整解，点击 **Exec**。本次选第二行
#9，新规划的解编号与结果可能变化。终端 2 的 `Execution disabled` 仅指自动执行关闭。

06 · 确认圆柱从绿色桌面抬升并转移，下降后开爪、解除附着并返回 home。
查看终端 1 的 `Completed trajectory execution with status SUCCEEDED`。
配置的放置底面偏移为 0.1 mm，独立运行的实际 XY 取决于所选完整解。

07 · 正常关停时先在终端 2、再在终端 1 按 Ctrl+C。若看到 move_group
退出码 -11，单独保留退出日志并区分此前的任务级执行结果。等待用户独立验收。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](../OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](../OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

继续复用上方命令及原配置。重新规划后按当次路径检查，历史编号仅供对照。发现预览疑似侵入台面时暂停执行，等待碰撞证据。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。
