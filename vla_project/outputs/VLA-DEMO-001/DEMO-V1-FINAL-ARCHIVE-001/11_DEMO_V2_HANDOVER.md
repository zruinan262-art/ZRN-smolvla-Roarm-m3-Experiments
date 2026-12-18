# Demo V2 单臂交接

目标设备为单台真实 RoArm-M3-S。Demo V2 尚未启动，云端仍为 CLOUD-PAUSE-001 / GPU_PAUSED_BY_USER。本轮没有连接硬件、启动 GPU、下载权重或训练。

| 可复用资源 | 位置与状态 |
| --- | --- |
| ROS 2 工作空间及 MoveIt 2 | ~/roarm_ws，[机器人包](../../../../src/roarm_main/) 与 [MoveIt 配置](../../../../src/roarm_main/roarm_moveit/config/roarm_m3/) |
| 官方 SDK 和 Waveshare LeRobot | SDK 读取与动作接口见 [硬件对接](../../../HARDWARE_ONBOARDING.md)。Waveshare 源码 ~/lerobot_waveshare，核实固定提交 39be85cdae8652aff83336e45f18e65693721f92，现有环境 ~/vla_envs/waveshare。 |
| π0 模型和配置 | 本机已见模型目录、配置及权重文件。[模型目录](../../../models/pi0_old_8f50aac/) · [选型](../../../MODEL_SELECTION.md) |
| 已完成云端验证 | 固定 π0 checkpoint 的 strict 加载和五轮真实模型推理已有历史结果。作为模型后端证据单列，端到端实机尚未验收。[历史推理结果](../../../RESULTS.md) |
| 数据、动作与安全 | [数据采集框架](../../../app/data.py) · [动作及控制](../../../app/control.py) · [安全边界](../../../SAFETY.md) |

后续在独立授权下开展硬件验收、关节/夹爪与相机标定、单臂示教方案、真实数据采集及同步验收，再进入 π0 微调和实机部署。Gazebo 物理夹持维持既有暂停点。当前下一项为 CLOSE-002 英文技术报告。

[V2 原计划](../../../demo/DEMO_V2_PLAN.md) · [原项目暂停点](../../../NEXT_TASK.md)
