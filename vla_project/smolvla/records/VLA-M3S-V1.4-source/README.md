# VLA-M3S-V1.4 实验脚本快照

这是本次离线实验在 F 盘实际使用的脚本，用于追踪计算方法。大文件、图像、权重、完整轨迹和已有的本机工具链留在原工作区。该目录不含机械臂通信程序。代码快照保留当时的本地路径、源观测编号、依赖和计算截止时间，不能从 Git 副本直接启动新一轮实验。

| 目录 | 对应归档，位于 F 盘 VLA_Resources 下 | 内容 |
|---|---|---|
| geometry | RoArm-M3-S/Offline/M3S-002.1-BALL-002 | URDF 运动学、夹爪表面、球位敏感性、MoveIt 轨迹审核、图表 |
| vision | SmolVLA/outputs/VLA-M3S-V1.4 | 源示范提取、比较不同相机和状态输入、推理结果统计 |

在原本机或有完整归档的机器，使用系统 Python 和 NumPy 从仓库根目录运行下列只读检查。命令检查归档校验和、重算源示范的五个相机条件误差、核对轨迹及反例，不需要 GPU、模型推理、相机或机械臂。

```bash
python3 -B vla_project/smolvla/scripts/verify_v14.py --root /mnt/f/VLA_Resources
```

详见[实验记录](../VLA-M3S-V1.4.md)。本次归档不授予运动权限。不得将诊断用采样点作为舵机指令。
