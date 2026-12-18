# VLA-DEMO-001 / OFFICIAL-FIRST-001

2026-12-02（Asia/Seoul）。OFFICIAL-001 至 OFFICIAL-006 已完成。OFFICIAL-007 的操作说明已备好，停在用户独立执行之前。OFFICIAL-005 首次完整成功发生在 14:43:37（Asia/Seoul）的第二次运行，官方完整解列表第二行（界面 #9），MTC Action UUID `fa6e3c8b135910815f432933975b5c43`，ROS GoalStatus 4（SUCCEEDED），MoveItErrorCodes 1（SUCCESS）。仅有一次成功执行，结束后关闭两条 launch 及记录器。

## OFFICIAL-001 / 002 源码与环境

- [Waveshare README §8.3](https://github.com/waveshareteam/roarm_ws/blob/40dbd84b553695212fab713e8465f817ba95454d/README.md#83-pick-place-demo) 的两条 launch 给出了官方 MTC 路径。GitHub commit API 和本地 Git 对象均确认固定提交 `40dbd84b553695212fab713e8465f817ba95454d`。[中文 ROS2 教程](https://docs.waveshare.net/RoArm-M3/ROS2-tutorial/) 给出相同 MTC 命令和 RViz Exec 步骤，教程的串口挂载及 roarm_driver 属于实机流程，本次只使用 README 和 launch 源码确认的 mock 流程。
- 本地 `ros2-humble` HEAD `b792457287f35d6eac350dbf54348cb9af5428f8` 继承固定提交。差异是既有 `build_first.sh` 和 `roarm_moveit/package.xml`，后者将 Mongo 仓库依赖换为 SQLite。官方 launch 中仓库节点的加入行处于注释状态。MTC、URDF/Xacro、SRDF、控制器及 IK 源码与固定提交一致，已安装可比对配置与本地源码一致。二进制沿用既有构建，验证了依赖解析和实际加载，未重新构建。
- 检查了 MTC 全目录、CMakeLists、package.xml、两条 launch、pick_place.cpp、pick_place_task.cpp、参数库与 YAML。Ubuntu 22.04.5 LTS、ROS 2 Humble、MoveIt 2.5.10、MTC 0.1.3、RViz 11.2.30、controller_manager 2.54.4、JointTrajectoryController 与 gripper_controllers 2.54.1。初检按插件命名查询的两个包名无结果，实际夹爪包为 gripper_controllers、IK 包为 roarm_moveit_ikfast_plugins，运行中均已加载。采样规划用 MoveIt Pipeline 和 OMPL RRTConnect，笛卡尔段用 CartesianPath，IK 用 RoArm-M3 IKFast。
- 启动后 Mock GenericSystem 和 hand_controller、gripper_controller、joint_state_broadcaster 均 active。world → hand_tcp 的初始平移约 [0.271, 0, 0.219] m。源码与运行证据见 01、02、04、11 和 18 号文件。

## OFFICIAL-003 / 004 实际命令及参数

每个终端先进入 ~/roarm_ws，依次加载 /opt/ros/humble/setup.bash 与 install/setup.bash。ROARM_MODEL=roarm_m3、ROS_LOCALHOST_ONLY=1。首轮 ROS_DOMAIN_ID=79，成功轮为 80，ROS_LOG_DIR 指向本地证据目录。先执行 `ros2 launch roarm_moveit_mtc_demo demo.launch.py`，控制器就绪后执行 `ros2 launch roarm_moveit_mtc_demo run.launch.py exe:=pick_place`，再从 RViz 选择完整解并点击 Exec。程序默认关闭自动执行，终端的 “Execution disabled” 指该自动选项。RViz 向 /execute_task_solution 发送独立 Action。

官方 YAML 采用一个高 0.05 m、半径 0.01 m 的圆柱，world 中基准 [0.3, 0, 0.2]，源码把圆柱中心上移 0.025 m。桌子 [0.4, 0.5, 0.1] m、基准 [0.3, 0, 0]，顶面位于 z=0。放置基准 [0.2, 0.2, 0.2]，源码叠加半高与 0.0001 m 偏移。接近及抬升范围均为 0.01–0.10 m，夹爪 open=1.5 rad、close=0 rad，抓取系偏移 [-0.03, 0, 0] m。沿用全部原版参数。

## OFFICIAL-005 阶段结果

| 步骤 | 成功轮实际结果 |
| --- | --- |
| 1. 初始状态 | ready，五个臂关节按基座、肩、肘、腕俯仰、腕旋转排列为 [0, 0, 2.618, -1.0472, 0] rad，夹爪 0 rad |
| 2. 加载场景 | 监控场景出现 table 和 object |
| 3. 完整规划 | 10 个完整解，RViz 选择第二行 #9 |
| 4. 张开夹爪 | 第 1 个 gripper Action 成功 |
| 5. 移向并接近物体 | 第 1、2 个 hand Action 成功 |
| 6. 闭合夹爪 | 第 2 个 gripper Action 成功 |
| 7. 附着 | 完整场景消息显示 object 附着在 hand_tcp，世界物体列表仅剩 table |
| 8. 抬升 | 第 3 个 hand Action 成功 |
| 9. 转移与下降至放置位 | 第 4、5 个 hand Action 成功 |
| 10. 再次张开 | 第 3 个 gripper Action 成功 |
| 11. 解除附着 | 完整场景重新含 table 和 object，附着列表为空 |
| 12. 离开放置位并返回 | 第 6 个 hand Action 即 move home 成功，五臂关节收敛到 [0, 0, 1.5708, 0, 0] rad，夹爪保持打开。固定源码创建了独立 retreat after place 阶段，但插入调用被注释。原版通过 move home 离开放置位，没有独立的笛卡尔撤离段。 |
| 13. 完整结果 | 12-retry-observation.jsonl 捕获 [4, 1]，11-demo-retry.log 记录 trajectory execution SUCCEEDED |

阶段名称按固定源码的任务顺序同控制器 Action 对应。记录器的场景坐标字段为 primitive 的局部姿态，零值不能当作 world 物体坐标。实际评估范围是 **MoveIt Planning Scene + mock 关节执行**。Gazebo 接触、摩擦及实体机械臂夹持均未运行或验收。

## 故障与复验

1. 首轮使用完整解 #10，抬升后转移时 MoveIt 的 waitForExecution 先超时，随后手臂控制器报告到位。任务为 ABORTED（6）和 CONTROL_FAILED（-4），见 02、07、10。首次场景观察器遇到 uint8 在 Python 中表示为 bytes，JSON 序列化异常，修复观察器后取回 Action 结果。第二轮独立域和新场景复验，选择另一条官方完整解，未改控制器或规划参数。单次成功未证明超时根因已消除。
2. 受限沙箱的 ROS 查询未完成，在允许的本地 ROS GUI/网络权限下重新采集。Xacro 的推断或弃用信息、重复节点名、实时 FIFO 权限、个别候选路径碰撞与 Action 最终成功均保留在原始日志。未安装软件或修改官方源码。

3. 成功结果已返回并保存后，发送 SIGINT 关闭两条 launch。两个 move_group 在退出清理期间报 exit code -11，RViz、控制器和 pick_place 进程已退出。记录器因关停抛出 ExternalShutdownException。保留退出日志，关停异常的根因尚未复核。

## OFFICIAL-006 / 007

原始终端、ROS 日志、观察记录、RViz 截图及 SHA256SUMS 在本目录。Demo、VLA 主项目与 learning_records 各追加路线决策或交叉引用，历史文件内容与证据保留。未执行 Git commit/push。GPU_PAUSED_BY_USER，未连接云端或实机。

用户独立操作见 [REPRODUCE.md](REPRODUCE.md)。当前暂停点是 OFFICIAL-007，等待用户独立复现与验收。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

复用基线为 Waveshare roarm_ws 的 ros2-humble 固定提交 `40dbd84b553695212fab713e8465f817ba95454d`、RoArm-M3 官方 MTC YAML 和原版 MoveIt mock 启动链。复用现有 ROS 2 Humble 工作区与构建，使用本机隔离 ROS 域。收尾未修改官方源码、运行实验、安装软件、连接实机或云端、提交、推送或上传。

| 编号 | 收尾状态 |
| --- | --- |
| OFFICIAL-001 | COMPLETED · 官方源码及教程 |
| OFFICIAL-002 | COMPLETED · 本地环境核对 |
| OFFICIAL-003 | COMPLETED · 官方 mock 启动 |
| OFFICIAL-004 | COMPLETED · 官方 MTC 运行 |
| OFFICIAL-005 | COMPLETED · 首次完整执行 |
| OFFICIAL-006 | COMPLETED · 原始证据归档 |
| OFFICIAL-007 | PASS / USER_VERIFIED · 用户独立验收 |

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
