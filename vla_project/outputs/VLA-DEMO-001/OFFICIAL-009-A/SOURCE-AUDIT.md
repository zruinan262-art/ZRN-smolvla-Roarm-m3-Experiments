# OFFICIAL-009.1–.2 · 官方源码审查

固定提交 40dbd84b553695212fab713e8465f817ba95454d，原始仓库
waveshareteam/roarm_ws，ros2-humble。工作区 Git HEAD b792457。
对照官方任务 C++、参数 YAML/生成库声明、头文件、demo/run launch、模型与 MoveIt 配置。

1. CurrentState 经 applicability test 检查圆柱未附着，MoveTo 开爪，
   Connect 连接到抓取动作。CartesianPath 接近沿 hand_tcp 正 X。
   GenerateGraspPose 按 15° 采样，ComputeIK 用官方偏置。
2. 允许物体与 gripper 关节组碰撞几何接触，闭爪后附着到 hand_tcp。
   抬升前临时允许物体与支撑体接触，沿 world +Z 抬升后恢复禁止。
3. Connect 移向放置，CartesianPath 沿 world -Z 下降，范围 0.03–0.13 m。
   放置 IK 使用原有参数。放置后开爪，恢复手与物体间禁止碰撞，解除附着。
4. 原 retreat after place 对 hand_tcp 设 IK 帧，沿 hand_tcp 局部 -Z，
   距离区间 0.12–0.25 m。插入行处于注释状态，源码未说明原因。
   原版解除附着后直接 move home。项目版启用该阶段并改为 world +Z，
   首测固定退 0.030 m。move home 排在撤离完成后。
5. MoveRelative 中 min=max 会切换为要求完整距离的分支。项目分别以
   FK 测量附着圆柱和 TCP 的端点变化，30 mm ±1 mm，横向漂移不超过 1 mm。
   官方 CartesianPath 通过 IK 回调和阶段 scene 检查碰撞，步长参数 0.01 m。
   RRTConnect 受 OMPL 离散运动有效性检查约束。仓库未显式配置
   longest_valid_segment_fraction 或 maximum_waypoint_distance。
6. RoArm-M3 的 base_link、link1–5、gripper_link 使用同名 STL 作视觉和碰撞
   网格，原点及尺度对应一致。hand_tcp 无自身碰撞网格。SRDF 的既有自碰撞
   排除对保留，阶段 ACM 按原版 diff 回放。工作台为盒体 400×500×100 mm，
   world 中心 (0.3, 0, 0.10)，顶部 Z=0.15。夹爪与工作台没有新增豁免。
7. 使用 mock_components/GenericSystem、position JointTrajectoryController 与
   GripperActionController。官方模型未配置有效速度上限，独立筛选对规划
   关节样本使用 1 rad/s 的项目阈值（另有 0.01 rad/s 数值余量），与官方
   TOTG 无 URDF 速度时的 1 rad/s 默认值一致。这是 mock 筛选阈值。
   GripperCommand 是位置目标。其几何扫掠按规划样本检查，不能从规划样本
   推断夹爪控制器实际物理速度。
8. 历史独立验收 #1、#6 没有对应 CDR、Action 或关节轨迹。#1 仅有 RViz
   疑似侵入的用户观察，#6 有成功与向上撤离的用户观察。OFFICIAL-008
   的 CDR 属于自动运行会话。新诊断使用 OFFICIAL-009-A / diagnostic-001，
   原因只能按新轨迹独立判断，不回填为历史碰撞证明。

## 独立筛选及度量细节

OFFICIAL-009-A 独立验证模块读取序列化原版 MTC Solution 的 start_scene、
有序 sub_trajectory 与 scene_diff。阶段结束才应用场景差异，保留实际终点
关节姿态，与执行能力的 scene diff 处理一致。阶段边界、轨迹节点与最多
2 ms 插值位置检查有限值、位置及速度约束、不允许碰撞。复用已安装手臂
JointTrajectoryController 的插值函数。夹爪位置目标对应的角度扫掠也检查。
FCL 距离采样最多间隔 10 ms，另含各轨迹节点和阶段两端。记录最小非接触距离、
关节位置、连杆对及阶段；12 mm 搜索范围外只使用下界。采用 2 mm 桌面 mock
预筛净空；相邻离散状态之间仍存在未观测距离，阈值不认证连续或实机安全。

阶段碰撞检查保留原 ACM，首次附着过渡仅把已识别的 object–table 单对、
深度 ≤1e-8 m 的数值相切单列。任何更多接触对、超过该深度的碰撞或其他阶段
不允许碰撞均拒绝。附着期间按圆柱姿态计算最低点并防止台面穿入。净空计算
排除预期 gripper_link–object 和 object–table 两对；其他连杆与圆柱以及
gripper_link 与台面保持筛选。原 ACM 未增加允许项。

排序先按筛选，再以 Cost、关节路径 L1 长度、采样速度变化量组成排序键。
有合格解后，成本严格更高者保留 CDR 并标为未筛选。不会把它们计作通过。
自动执行只发送通过验证的候选。独立验收用 RViz 观察实际执行，避免手动 Exec。

首次诊断用官方 demo 两个 MoveGroup。开发-001 发生场景服务竞态，MTC 读到
无 object 的场景。复验在项目 launch 内引用官方 roarm_moveit.launch.py，
由同一个 MoveGroup 启用官方 ExecuteTaskSolutionCapability 并提供场景服务。
控制器、RViz、模型和规划插件均沿用官方。未修改官方包。
