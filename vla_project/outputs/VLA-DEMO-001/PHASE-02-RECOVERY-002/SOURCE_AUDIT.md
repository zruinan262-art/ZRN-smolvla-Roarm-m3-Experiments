# 001.4.3-R.1 · 版本与机制

版本来自本机 dpkg，见 versions.log。Gazebo Classic 11.10.2+dfsg-1，gazebo_ros2_control 0.4.10，controller_manager 2.54.4，joint_trajectory_controller 2.54.1。Gazebo 插件的 0.4.10 源码使用 GZ-FAST-009 已校验的同版本副本。其余实现使用官方对应 release tag 源码，下载命令和退出码见 source-download.log。源文件未编译进官方包，也未修改。

| 机制 | 文件、函数、行号（1 起始） | 核对结论 |
| --- | --- | --- |
| GazeboSystem 初始化及注册 | GZ-FAST-009/logs 下 source/gazebo_system-0.4.10.cpp，initSim 134–179，registerJoints 324–352 | 获取 hold_joints，注册关节并分配原生接口缓存。 |
| position state / velocity state | 同文件 registerJoints 394–438 | 有配置值时解析，否则注册状态的默认值为 0.0。Demo position state 由 URDF 明示初值；velocity state 未明示，初始缓存为 0.0。 |
| position command 与原生初值 | 同文件 457–494 | position 句柄指向独立命令内存。设为 position 初值，并从初始化路径设置原生角度。状态与命令各自存储。 |
| 硬件读取 | 同文件 read 777–785 | 从 Gazebo 原生角度、速度刷新 state；不刷新 position command。 |
| 模式切换 | 同文件 perform_command_mode_switch 722–774 | position 请求置位；不使用 state 重置 position command。 |
| 有认领后的写入 | 同文件 write 818–874，尤其 852–856 | position 分支直接 SetPosition 目标，再把原生关节速度设为 0；速度字段不能表示离散位置跳变。 |
| 无认领分支 | 同文件 871–874；gazebo_ros2_control_plugin-0.4.10.cpp 188–192、335、351 | 默认 hold_joints=true；无有效模式时的保底为 SetVelocity(0)，并无位置快照持续保持。 |
| 仿真更新周期 | gazebo_ros2_control_plugin-0.4.10.cpp Update 424–450 | 在 world update begin，以周期执行 read、update，随后每个物理更新调用 write。 |
| manager 首次及切换顺序 | source/controller_manager.cpp，read 2173–2176，update 2178–2230，write 2233–2236 | 当前已 active 的控制器先 update；末尾 manage_switch；新控制器通常尚未执行本周期 update。 |
| mode/归属/激活 | 同文件 manage_switch 1450–1479；activate_controllers 1577 起，1628、1645–1680 | 先切硬件模式，再向控制器交付借用的命令/状态接口，再调用激活。 |
| JTC 激活的参考来源 | source/joint_trajectory_controller.cpp on_activate 953–1030；command/state 467–525、430 起 | 配置允许且接口覆盖状态时可从命令读；否则从状态读。当前配置 position command + position/velocity state，因无 velocity command，命令整组读返回 false，即使参数 true，仍回退到 state。 |
| JTC hold 初始化与写入 | 同文件 1027–1029、1617–1625、update 184–196、310 | 激活时排入 hold，参考等于实际 state；后续 update 才写位置命令。更改参考选项无法填补激活当周期的旧命令间隙。 |

GZ-FAST-009 的源码实际根目录为 ~/gazebo_learning/roarm_m3_sim/logs/GZ-FAST-009/source/。若需要精确区分每次 write 的内部调用时间，本轮没有直接观测。原生探针在 WorldUpdateEnd 读取实际状态，控制器状态和 JTC reference 按消息时间戳保存，项目适配器的 SEED 记录借用接口旧值及本周期读得状态。未修改、重新编译或安装官方插件。

## 证据与修正

原 F 对照保持 ground_plane 降低 2 mm、重力 −9.81 及固定 world_to_base_link。原生基座 Z 约 0.0701 m，全程漂移小于 1 nm。没有桌、球、摄像头或 MoveIt。基线本轮清晰记录 J3 在同一 1 ms 间隔从漂移后的状态返回配置初值附近，而速度字段只有约 0.048 rad/s。与源码的旧命令缓存被首个 position 写入消费的机制一致。没有采集官方插件内部首次 SetPosition 调用本身。

项目本地 SeededJTC 继承已安装 JTC。激活回调以接口全名匹配 position state，全部状态均有限才将实测值写入已借用的 position command，然后委托原 JTC 从状态初始化 hold。它不直接调用 Gazebo 位姿写入，不改变速度限位、物理引擎或官方结构。仅替换两条诊断控制器类型，其他参数不变。无需再改变暂停顺序、hold_joints、物理步长或 ODE 参数来定位本问题。

原生每物理步和 ROS2 时间序列分别检查有限、角度与速度；从控制器全部 active 且唯一 J6 接口归属确认后的时间开始验证 5 秒稳态。启动阶段低速位移仍记录并接受同样的速度门控，接管后的无目标稳态另有 0.001 rad 漂移门限。具体每组六轴统计及缺失观测见 timeline.jsonl。
