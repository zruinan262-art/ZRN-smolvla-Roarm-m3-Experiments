# 001.5-R.10 · J6 Effort 接口源码审查

本机 Gazebo Classic 11.10.2+dfsg-1，libode8 0.16.2，gazebo_ros2_control 0.4.10，controller_manager 2.54.4，joint_trajectory_controller 与 gripper_controllers 2.54.1。以 environment.log 和 gripper-version.log 为准。Gazebo 采用官方 gazebo11_11.10.2 tag 的对应三个源码文件；本地旧证据的固定版本仍为主要依据。行号基于归档实文件。

| 环节 | 源码及行号 | 结论 |
| --- | --- | --- |
| 接口初值 | GZ-FAST-009/source/gazebo_system-0.4.10.cpp，initSim 134–179，registerJoints 330–338、394–438、439–446、456–456、492–494、533–550 | 独立 state/command 缓存。effort 命令句柄绑定 joint_effort_cmd_。若有 effort state 初值则用于初始化命令；初始化循环还可 SetForce。设定 position state 初值时，命令接口循环内会 SetPosition，即使接口是 effort。原被动无命令接口会跳过该路径。 |
| 认领与释放 | RECOVERY-002/source/controller_manager.cpp manage_switch 1450–1479、deactivate_controllers 1487–1509、activate_controllers 1577–1695，update 2178–2235 | 硬件切换在本周期活动控制器更新后执行；接口按名称认领，交给回调后激活，停用释放，激活失败也可能在后续清理前经历 mode switch。不同名字的同轴 position/effort 不会仅因资源名称不同而自动互斥。 |
| 位掩码与优先级 | gazebo_system-0.4.10.cpp perform_command_mode_switch 722–774；write 851–874 | 启动请求按位 OR，停止分支对掩码做 AND，未验证其它多接口组合。position 分支早于 velocity 与 effort。混合设计禁止同一轴导出两个命令接口。 |
| 读取 | 同文件 read 777–785；本轮 source/ODEJoint.cc GetForce 1159–1163 | angle/velocity 原生读取；effort state 取 GetForce，ODE 返回已记录的施力命令，并非测得夹持力或接触反力。 |
| 写入 | 同文件 859–860；同版本 gazebo_ros2_control_plugin-0.4.10.cpp Update 424–450 | 每个物理更新 write。EFFORT 分支调用 SetForce(0, joint_effort_cmd_[j])；路径中没有显式有限值、safety timeout 或夹持力闭环。 |
| ODE 施加力矩 | source/ODEJoint.cc SetForce 1123–1133、SaveForce 1135 起；source/ODEHingeJoint.cc SetForceImpl 157–163 | CheckAndTruncateForce → 记录力 → SetForceImpl → dJointAddHingeTorque。记录的多次调用还可能累加，不能用单次裁剪替代命令唯一性。 |
| effort/速度限制 | source/Joint.cc 189–196、CheckAndTruncateForce 937–962 | 读取 limit 字段。有限命令下按 effort limit 对单次 SetForce 裁剪。只有速度已超过限值且力矩会同向加速时才归零，没有主动制动。约束推挤、惯性、NaN 或相邻位置差分均须独立监管。 |
| position 限制 | source/Joint.cc Init 379–385；source/ODEJoint.cc 288–319、458–462 | 关节位置限制传给 ODE 的 HiStop/LoStop。它是约束求解，不是每步位置裁剪；历史真实原生 q=2.0944 超过仍生效的 1.5 rad 字段。 |
| 无活动控制器 | gazebo_system-0.4.10.cpp 549–550、871–873 | hold_joints 只对有命令接口但当前未进入控制模式的轴调用 SetVelocity(0)，不等价于安全抱闸；历史无 J6 命令接口属于另一种被动状态。 |
| JTC effort | RECOVERY-002/source/joint_trajectory_controller.cpp 295–329、723–739、795–805、1055–1099 | effort-only 需要 position/velocity state；轨迹位置速度误差走 PID，另有速度前馈，不是原样输出外部扭矩或接触力目标；停用写 0 并释放，不能视为安全停机。 |
| 项目 SeededJTC | demo/physics/recovery002/seed.cpp on_activate | 严格接收 position command，使用 position state 预填，J1–J5 可保留；对 effort 句柄返回 ERROR。 |

RoArm 原 xacro 225–234 中 J6 保持 0–1.5 rad，但 effort=0、velocity=0。现用派生仿真模型（RECOVERY-003/R3-24 对应完整目录）URDF 237–244 为 0.3 N·m 和 0.6 rad/s，展开 SDF 415–425 同值。这是仿真配置给出的上限，未验证实机额定能力，也未完成本轮动态 effort 验证。

已安装 position_controllers/GripperActionController 与 effort_controllers/GripperActionController，见插件 XML 3–15，二者共用 libgripper_action_controller.so。安装头文件 hardware_interface_adapter.hpp 144–175 的 effort 适配器启动时写零、按位置/速度误差 PID、按目标 max_effort 裁剪。gripper_action_controller_impl.hpp 173–184 可按 stall 配置给出成功，310–337 停用释放并单轴声明接口。stall 成功无法证明真实夹持。独立 effort_controllers/JointGroupEffortController 和 ForwardCommandController 所属包、插件和文件在受查系统与项目 overlay 未找到。JTC 已安装。未加载任何控制器做运行验证。
