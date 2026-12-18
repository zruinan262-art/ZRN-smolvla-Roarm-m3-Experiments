# 变换审计

采用列向量和米。T_A_B 将 B 坐标表达转换为 A 坐标表达。world 到 base_link 是 URDF 固定 Z 平移 0.0701 m。hand_tcp 是 link5 的固定子框架。gripper_link 是 link5 的独立活动子框架。原抓取框架由 hand_tcp 加项目抓取偏移构成。MoveIt 附着父框架为 hand_tcp。

T_world_object = T_world_tcp × T_tcp_object。

全位姿约束下 T_world_tcp_desired = T_world_object_desired × inverse(T_tcp_object)。

历史 ComputeIK 按 target_pose × inverse(world_ik_frame) × world_link 计算连杆目标。GeneratePlacePose 已将附着 object 声明为 IK 框架。历史项目使用显式抓取框架覆盖此属性，导致解算的是不同的框架。IKFast 的 TranslationDirection5D 仅使用 TCP 位置和局部 Z 轴方向，剩余转角实际由解决定。给定该转角，附着物中心约束要求 p_world_tcp = p_world_object_desired − R_world_tcp × p_tcp_object。

evidence/transform-baseline.json 有 OFFICIAL-014 十轮的独立真值、视觉估计、实际抓取和释放 FK、规划与实际附着、所选 MTC 目标、规划下放终点、反馈采样差及带符号残差。目标生成位姿从所选解 target frame 标记轴中心反解。旋转误差为相对旋转主角。球体的旋转仅为变换计算内部状态。

历史 Mock 渲染器从实际附着的 PlanningScene 消息取得 T_tcp_object，记录夹爪释放终态附近的反馈 FK。因此 Mock 附着与规划使用相同约束。独立真值坐标只与估计及结果比对。
