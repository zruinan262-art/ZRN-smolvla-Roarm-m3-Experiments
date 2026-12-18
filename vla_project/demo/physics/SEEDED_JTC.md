# SeededJTC · VLA-DEMO-001 技术记录

适配器源码位于 recovery002/seed.cpp，项目包 vla_startup_seed 0.0.1，独立插件类别 vla_startup_seed/SeededJTC。使用 ROS2 Humble 已安装的 JointTrajectoryController 2.54.1、controller_manager 2.54.4 与 gazebo_ros2_control 0.4.10，Gazebo Classic 11.10.2。此记录仅覆盖隔离本地仿真。

GazeboSystem 的 position state 随 read 更新，position command 缓存可保留初始值。控制器切换在 manager update 末尾，随后的同周期 write 可消费旧位置。适配器在 on_activate 按接口全名将有限的 position state 写进已借用 position command，再调用上游 JTC 激活。原 JTC 继续负责 FollowJointTrajectory、插值、状态和取消。项目适配器未修改官方源码，不直接调用 Gazebo 位姿写入。

RECOVERY-002 三次冷启动分别通过 5 仿真秒，另验证 +0.015 rad 低幅轨迹，绝对误差约 5.03e-5 rad，+0.025 rad 目标取消接受、终态 5，随后 0.8 仿真秒无续跑。两种平面场景各通过整机无目标稳态。适配器源码、编译证据、overlay、每物理步数据、控制器认领及 SHA256 保存在 ../../outputs/VLA-DEMO-001/PHASE-02-RECOVERY-002/。

当前物理基线同时使用地平面下移 2 mm、固定基座、唯一 J6 位置接口、已验证的定时插值、原生速度与逐物理步位置差分门控。RECOVERY-003 每轮启动前逐字节对比控制 YAML 和派生机器人 URDF，复用 RECOVERY-002 已有 overlay 与原生插件。完成无目标稳态后才进入物理任务。

接管和低幅验收的结论限于所测配置。原有短开夹在逐步差分保护下曾失败；在负载下，J6 或其他关节同样可能出现速度/差分违规。适配器未验证实机、effort/velocity、不同版本插件、实际带球连续抬升、完整 V1 任务或正式成功率。门控越限必须确认取消或保持锁定。
