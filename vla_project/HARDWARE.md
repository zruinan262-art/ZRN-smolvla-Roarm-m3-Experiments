# 硬件

目标为两台 RoArm-M3-S。预计 2026-12-06 到货，当前到货及实机验收待完成。记录模板包含设备、连接、供电、相机、隔离区域、批准与验收结果。

## VLA-002.2 静态兼容性记录

默认同名 main Leader 与 Follower，SDK 构造即可能打开串口。实际 Leader 能否受控需核对供电、固件、角色并单独验证。摄像头默认 OpenCV laptop=0、phone=2，30 FPS、640×480；实际设备映射待确认。

## VLA-002.2-2 远程证据与历史版本核对

roarm_m3.py:39–57 使用相同 SDK 类建立两种角色，:133–157 只读 Leader 并写同名 Follower，:243–281 的控制目标仅为 Follower。Role 重配可做单臂验证候选，每个物理端口只能由一个控制实例拥有；Leader 的供电、驱动、固件和受控反馈待实机核对。适配器构造会实例化 SDK。

## VLA-DEV-007.1 / 007.3

静态顺序以代码 app/teleop.py 的 JOINTS 为准。依次为 base_link_to_link1、link1_to_link2、link2_to_link3、link3_to_link4、link4_to_link5、link5_to_gripper_link。ROS2 JointState 用 radian，项目跟随器 degree 带真实 signs/zero 的显式映射。电子夹爪是最后一维的候选语义，工作模式和方向 UNKNOWN。config/device_calibration.json 中设备和标定未知值为 null，锁定。
