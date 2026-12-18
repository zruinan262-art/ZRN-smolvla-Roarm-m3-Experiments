# VLA-DEMO-001 / OFFICIAL-008 · 官方 MTC 桌面抓放

2026-12-02 15:26:02（Asia/Seoul）首次完整执行通过。MTC Action UUID
`4c7b48a3b7d472b54b495bd51e391c55`，GoalStatus=4（SUCCEEDED），
MoveItErrorCodes=1（SUCCESS）。只执行一次，随后关闭进程。OFFICIAL-008.1–.6
已完成，OFFICIAL-008.7 说明已备，用户独立验收待完成。GPU_PAUSED_BY_USER。

## 基线和坐标

- 原始证据 61/61、OFFICIAL-007-CLOSE 证据 22/22 在实验前均核验通过。
  OFFICIAL-FIRST-001 为 COMPLETED，OFFICIAL-007 为 PASS / USER_VERIFIED，
  OFFICIAL-008 起始为 CANDIDATE / NOT_RUN，细分编号未发现冲突。
- 官方源为 waveshareteam/roarm_ws，ros2-humble，固定提交
  `40dbd84b553695212fab713e8465f817ba95454d`。本地 HEAD 为
  `b792457287f35d6eac350dbf54348cb9af5428f8`，相对固定提交的既有差异仅
  build_first.sh 和 roarm_moveit/package.xml。MTC 包源码与固定提交相同。
- 官方 run.launch.py 只提供 exe，硬编码配置文件位置。项目 launch 复用其
  get_moveit_config 和同一已安装 pick_place，加载项目自有 YAML。
  复用 Ubuntu 22.04.5、ROS 2 Humble、MoveIt 2.5.10、MTC 0.1.3、
  RViz 11.2.30、IKFast、OMPL RRTConnect、CartesianPath、Mock 控制器。
- 成功配置相对官方仅改变三个 Z 值（m），table_pose 0→0.15，
  object_pose 0.20→0.15，place_pose 0.20→0.15。偏移保留 0.0001 m。
  桌面大小 400×500×100 mm，world 中心 (0.3, 0, 0.10)，上表面 Z=0.15。
  圆柱直径 20 mm、高度 50 mm。实测初始中心 (0.3, 0, 0.175)，底面 0.15。
  名义放置中心 (0.2, 0.2, 0.1751)，实测释放后中心
  (0.2189440299, 0.1721118960, 0.1751001573)，圆柱竖直。
  实际底面 Z=0.1501001573，距台面 0.100157 mm。圆柱足迹在桌面有效范围内。
  放置 XY 相对 YAML 名义中心偏约 33.7 mm。实际中心与保存解 #325 的
  detach stage 完全一致。官方 place 生成阶段保持名义位置并采样方向，
  包装器显式使用 hand_tcp 偏置 IK 帧。观察到的 XY 差异按实际场景归档，
  不声称精确到名义 XY，也未执行额外试验追溯各变换的贡献。

## IK、碰撞与执行

| 台面 Z（m） | 唯一实验变量 | 观测 |
| --- | --- | --- |
| 0.00 | 将名义抓放底面移到官方台面 | 0 条完整解，25 个抓取姿态均未通过 grasp pose IK，提取的失败解标记 no IK found |
| 0.10 | 同步提高台面和抓放目标 | 0 条完整解，grasp pose IK 为 0/25 |
| 0.20 | 用历史已通过的目标高度测试升高台面 | 初始化 ready 时发生 table–gripper_link 碰撞，open hand 返回 START_STATE_INVALID |
| 0.15 | 在 0.10 的 IK 失败与 0.20 的起始碰撞界限间测试 | 10 条完整解，成功解通过官方抓放 IK、碰撞检查和笛卡尔轨迹要求 |

0.15 m 轮保存了官方失败候选的 IK、link5–object 碰撞与最小接近距离未满足证据；
保留官方碰撞检查和阶段允许碰撞关系。IK 及碰撞验收以完整解和已执行轨迹为依据，
没有测量全路径的数值最小净空。所有高度中只执行 0.15 m 轮的一条完整解。

1. 起始 ready，控制器激活，world→hand_tcp 约 (0.271, 0, 0.219) m。
2. 初始场景记录 table 和 object，初始圆柱底面与台面齐平。
3. 规划 10 条完整解。RViz 列表第二行 #9，成本 19.3207。场景位姿与 CDR
   对照后确认对应 `z150/solution_325.cdr`，另保存了可取得的其他完整解。
4. 夹爪 Action #1 张开，手臂 Action #1、#2 完成移动和接近。
5. 夹爪 Action #2 闭合，场景确认 object 附着到 hand_tcp。
6. 手臂 Action #3 抬升、#4 转移，期间持续附着，#5 完成下降。
7. 夹爪 Action #3 再次打开，场景确认解除附着及物体返回世界列表。
8. 手臂 Action #6 返回 home，夹爪约 1.49999 rad。官方独立 retreat 阶段
   未插入任务，原版直接以 move home 离开放置位置。
9. 六次手臂 Action 均为 SUCCEEDED / error_code=0，三次夹爪 Action 均
   为 SUCCEEDED / reached_goal=true。任务级 Action 结果为 SUCCEEDED / SUCCESS。

## 命令与故障

- 旧两条本地官方 launch 经 SIGINT 退出，确认旧节点进程已经退出后才在隔离域
  81 启动。环境为 ROARM_MODEL=roarm_m3，ROS_LOCALHOST_ONLY=1。
- 终端 1 使用 `ros2 launch roarm_moveit_mtc_demo demo.launch.py`。
  终端 2 使用 `ros2 launch "$A/tabletop.launch.py" scene_config:="$A/tabletop_z150.yaml"`，
  A 为本目录绝对路径。其他轮同命令分别传入 z000、z100、z200 的配置。
  观察器执行 `python3 "$A/observe.py" "$A/z150"`，只读取 ROS 运行证据。
- 四次 pick launch 关停均为 0。demo 外层工具会话退出 143，两条 move_group
  关停时分别退出 -11，发生在完整 Action 成功之后。关停进程检查已无本轮目标 PID。
  本轮执行未复现历史控制器等待超时，原故障证据继续保留。
- `demo.log`、`exit-codes.log`、`z150/observe.jsonl`、`z150/solution_325.cdr`、
  `z150/{selected,during-exec,final}.png` 为主要证据。完整校验见 SHA256SUMS。

现行验收范围是 MoveIt Planning Scene + Mock Controller。Gazebo 接触与摩擦、
实体机械臂抓取和名义 XY 精确放置未获验证。官方源码未改，未安装或重编，
未连接实机/云端、上传、提交或推送。停止自动运行，等待 OFFICIAL-008.7 用户独立验收。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](../OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](../OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

用户反馈仅验证其独立运行。原自动运行 Action 与轨迹仍保留在上文，独立运行没有随附 Action UUID、时刻或轨迹证据。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。
