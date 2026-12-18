# OFFICIAL-007 · 用户独立复现

以下两组命令分别在两个本地 Ubuntu 终端执行。它们使用同一个本机 ROS 域。终端 1 持续运行，看到控制器激活后才打开终端 2。

```bash
# 01 · 终端 1：进入现有工作区并加载 ROS Humble 与已编译的官方包。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
# 02 · 终端 1：选择 RoArm-M3，把 ROS 通信限制到本机域 80，启动官方界面。
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=80
ros2 launch roarm_moveit_mtc_demo demo.launch.py
# 等待 FakeSystem 激活，hand_controller、gripper_controller、
# joint_state_broadcaster 均配置并激活，RViz 窗口正常显示。
# 终端 1 保持运行。以下命令在另开终端 2 后执行。

# 03 · 终端 2：加载相同工作区、型号及本机 ROS 域。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=80
# 04 · 终端 2：启动官方 Pick & Place，等待完整规划。
ros2 launch roarm_moveit_mtc_demo run.launch.py exe:=pick_place
```

05 · RViz 的 Motion Planning Tasks 面板中点击根任务 `pick_place_task`，在右侧点击一条完整解，再点 **Exec**。本次成功选第二行，重新规划的编号、成本和可用解数量可能变化。终端 2 应出现 `Planning succeded`。若紧随 `Execution disabled`，仍可用 RViz Exec，含义为关闭节点自动执行。

06 · 观察开爪、移动与接近、闭爪、圆柱在 Planning Scene 中随手爪抬升并移动、放置后开爪、脱离并回到 home。终端 1 应出现 `Completed trajectory execution with status SUCCEEDED`。如果出现 `waitForExecution timed out`，保存当次日志。从干净场景用另一条完整解复验。结束时对终端 2、再终端 1 分别按 Ctrl+C。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

复用基线为 Waveshare roarm_ws 的 ros2-humble 固定提交 `40dbd84b553695212fab713e8465f817ba95454d`、RoArm-M3 官方 MTC YAML 和原版 MoveIt mock 启动链。复用现有 ROS 2 Humble 工作区与构建，使用本机隔离 ROS 域。收尾未修改官方源码、运行实验、安装软件、连接实机或云端、提交、推送或上传。

```bash
# 01 · 终端 1：加载 ROS Humble 和现有工作区，设置本机演示域。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=80
# 02 · 终端 1：启动官方 mock 控制和 RViz。待三个控制器激活，保留此终端。
ros2 launch roarm_moveit_mtc_demo demo.launch.py

# 03 · 另开终端 2：加载相同工作区和本机演示域。
cd ~/roarm_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
export ROARM_MODEL=roarm_m3 ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=80
# 04 · 终端 2：运行官方抓取放置任务，等待完整规划。
ros2 launch roarm_moveit_mtc_demo run.launch.py exe:=pick_place
```

RViz 的 Motion Planning Tasks 面板中，选择根任务 `pick_place_task`，在右侧选完整解并点 **Exec**。
核对物体附着、抬升、转移、解除附着及回到 `home`，并检查终端 1 的 `SUCCEEDED`。
结束时依次在终端 2 和终端 1 按 Ctrl+C。以上为已归档的标准流程。

候选恢复计划见 [OFFICIAL-008](OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。
