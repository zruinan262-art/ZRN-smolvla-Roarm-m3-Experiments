# SMOL-005-RECOVERY-001

恢复点为 SMOL-FAST-TRACK-002 / SMOL-005.3 ACTION_MAPPING_NOT_VERIFIED。实际控制命令 0，未启动控制器。全量数据分析、源码追溯和独立诊断已完成。RoArm-M3-S 部署映射未通过。

## RECOVERY-001.1–001.2 源码与证据

| 来源和固定版本 | 路径与位置 | 可确认范围 |
|---|---|---|
| polrolnik2/smolvla_roarm_m3_candy_pick_place `e5c7ba30120e9607d23d64481b8ee7eee8fcf43a` | README.md 5、15、22–31；policy_preprocessor.json 43、86–90；policy_postprocessor.json 5、18–22 | 数据集引用、相机重命名、State / Action mean/std。模型原始输出经反归一化回数据集数值尺度 |
| rtrtwrw/roarm_m3_candy_pick_place `b0f360f313dec836d91c4cdc6e825f6b14c29891` | README.md 15、28、43–62、170；meta/info.json、meta/stats.json、meta/episodes、meta/tasks.parquet | 20 Hz、六个字段、72 Episode。Hub API 显示 9 文件、3 个上传提交，无采集脚本或标定表 |
| GHOST / EMMIBS `768bddde76ea1709f50eb0af94cfdc82481a8b45` | emmibs/index.html 265–283；paired/roarm_m3_pro_trajectories/{fixtures/fake_clean.csv,replay_logs/fake_clean_replay.csv} 第 1 行列名、第 2–241 行轨迹 | 页面直接链接本数据集并标注 RoArm-M3 Pro。公开 fixture 和实际重放日志的六列 cmd 完整匹配 Episode 33 帧 0–239，最大差 4.982e-7；cmd 与 sent 一致。网站的 ref_roarm.json 自标 placeholder，未用其参数启用控制 |
| waveshareteam/lerobot 与本地 ~/lerobot_waveshare `39be85cdae8652aff83336e45f18e65693721f92` | lerobot/common/robot_devices/robots/roarm_m3.py，motor_features 74–86，teleop_step 123–203，capture_observation 205–241，send_action 243–281 | SDK 角度读取、leader 绝对目标和 follower 回读，字段为字符串 1–6；该实现无法证明目标数据集使用相同采集器 |
| 本地安装的 Waveshare SDK roarm_sdk 0.1.0 | ~/vla_envs/waveshare/lib/python3.10/site-packages/roarm_sdk/generate.py，joints_radian_ctrl 102–110，joints_angle_ctrl/get 136–155；common.py，JsonCmd 18–22，handle_m3_joints_radian 146–148，handle_m3_joints_angle 179–183 | 102 是多关节弧度命令，122 是角度命令；SDK 将夹爪量转换为 π−q 或 180−θ。SDK 软件与固件接口的换算本身无法证明数据集夹爪定义 |
| waveshareteam/roarm_ws，本地官方驱动最后修改 `ea06ff5c740dab12af415c452ff625a673a49e0a` | src/roarm_main/roarm_driver/roarm_driver/roarm_driver.py，handle_m3_joint_states 31–40，joint_states_callback 52–65；RoArm-M3 Xacro，165–235 | ROS2 名称、位置顺序和弧度接口；URDF 各局部 +Z 轴及位置限位 |
| metrox-eth/lerobot_robot_roarm_m3 `fdf673e639db3af867b2fb731b59f115c4a832d1` | lerobot_robot_roarm_m3/roarm_m3_follower.py，JOINT_NAMES 45、_motors_features 133–135、get_observation 235–249、send_action 259–308 | 独立插件用 wrist_tilt / wrist_roll；未发现其与目标数据采集之间的来源链路 |

公开入口为 [GHOST 项目](https://ghostpai.github.io/emmibs/)、[固定版 GHOST 源码与轨迹](https://github.com/ghostpai/ghostpai.github.io/tree/768bddde76ea1709f50eb0af94cfdc82481a8b45)、[固定版 Waveshare LeRobot](https://github.com/waveshareteam/lerobot/tree/39be85cdae8652aff83336e45f18e65693721f92)、[Waveshare 通信及控制文档](https://www.waveshare.com/wiki/RoArm-M3_Control_Robotic_Arm_with_Commands)。SDK common.py SHA256 为 7a855ec4ab6b60b84ba49f2ea041d9ba59d4f106f074f4bd97174ffddef23083，generate.py 为 968b6911b4393f3935f993bdc28828831f2f399a436b17b5bc1f0a23967ef51b。

## RECOVERY-001.3–001.7 统计、映射与恢复状态

原始 State / Action 全量 27,418 帧，72 Episode，所有值有限。对每列保存最小、最大、均值、总体标准差、九分位点、同时间相关系数及下一帧相关系数。相邻变化量只在同一 Episode 内计算。Episode 起止的完整六维值及直方图已保存。夹爪分布保留连续值，物理开闭阈值为 NOT_VERIFIED。同时间 State/Action Pearson r 为 0.9301–0.9899，下一帧 State 与当前 Action 为 0.9398–0.9937。相关性用于说明数据关系。

| 数据列 | ROS2 候选关节 | URDF 范围 rad | 原始 State 范围 | 原始 Action 范围 | 恒等假设 Action 越限 |
|---|---|---|---|---|---:|
| base.pos | base_link_to_link1 | -3.1416 至 3.1416 | -1.5125 至 1.5186 | -1.5202 至 1.5263 | 0 |
| shoulder.pos | link1_to_link2 | -1.5708 至 1.5708 | -1.5739 至 1.0109 | -1.6920 至 1.0124 | 11 |
| elbow.pos | link2_to_link3 | -1 至 2.95 | 0.5522 至 2.9790 | 0.5277 至 3.2551 | 4,401 |
| wrist.pos | link3_to_link4 | -1.5708 至 1.5708 | -1.2763 至 1.5677 | -1.2809 至 1.8024 | 12 |
| roll.pos | link4_to_link5 | -3.1416 至 3.1416 | -3.0741 至 1.9037 | -2.8455 至 1.8607 | 0 |
| gripper.pos | link5_to_gripper_link | 0 至 1.5 | -0.0690 至 1.1290 | -0.0583 至 1.1259 | 15,860 |

GHOST 的 Pro 实际重放提供了原始数据可直接作为该实验平台目标位置序列的证据。数据集 State 与 Action 的所有六列均落在 2π/4096 的候选弧度编码器网格 0.002 tick 内，强支持源数值是弧度式关节角，物理单位的采集器实现仍无直接源码证据。**六关节的 Pro → S 符号、零位和物理关节范围关系均为 NOT_VERIFIED，夹爪开合方向、传动行程和偏移也为 NOT_VERIFIED。** URDF 局部轴和 SDK 命令方向只证明各自的接口。

恒等弧度假设造成 State 8,789 帧与 Action 16,000 帧至少一项越限。角度转弧度假设分别为 8,657 与 15,860 帧，减少越限的结果无法建立单位证据。负夹爪值也出现在公开 Pro 回放的 sent/pos 中，所以这些样本属于目标 S 仿真限位冲突，物理异常尚未证实。未裁剪、缩放或修改限位。经认证的双向映射、转换后全量 stats 和数值往返精度均受阻。档案分别保存原始 Parquet、按 checkpoint mean/std 重算的归一化统计以及上一轮真实模型的原始与反归一化动作摘要。

## RECOVERY-001.8–001.10 安全与相机

recovery_safety.py 独立审核已标注为仿真关节弧度的合成路径。检查位置、段速度、步幅、观测有效期、推理期限、Stop／Reset 与代次隔离。逐段调用自碰撞和环境碰撞审核，缺少检查器或结论不确定时拒绝。解析测试使用线性扫掠球体，覆盖两端安全但段内自碰撞或环境碰撞的反例。整机几何、真实拟执行轨迹的时序与 MoveIt 碰撞检查器未接入；现有测试无需控制器且所有路径保持映射锁定。7 项新增测试和既有 6 项回归通过。推理期限在收取结果时审核，未验证中途取消。

recovery_camera.py 只读复用冻结版本的 FK，在两个合成快照上计算 link5，腕部相机光轴与参考点随相对位姿更新。Wrist 平移 30.88 mm，变化 117,201 像素，Front 固定且变化 0 像素。渲染采用静态场景几何与合成挂载，不构成实测标定或执行反馈。本轮控制命令 0，未做 Mock 闭环，也未生成自主运动视频。两帧并排图为诊断证据。

## 复现与归档

从 ~/roarm_ws 运行。analyze 读取完整数据集生成图表，provenance 解析固定版公开 CSV 并生成数值比对，camera 渲染静态关节快照，test 运行安全测试，verify 核验三个清单。生成命令保护历史输出目录。

```bash
bash vla_project/smolvla/scripts/run-recovery.sh analyze
bash vla_project/smolvla/scripts/run-recovery.sh provenance
bash vla_project/smolvla/scripts/run-recovery.sh camera
bash vla_project/smolvla/scripts/run-recovery.sh test
bash vla_project/smolvla/scripts/run-sim-preview.sh test
bash vla_project/smolvla/scripts/run-recovery.sh verify
```

F 盘 SmolVLA/outputs 下有 SMOL-005-RECOVERY-001、SMOL-005-RECOVERY-001-provenance、SMOL-005-RECOVERY-001-camera 三个证据目录。对应 SHA256 清单在 manifests。错误记录见 [ERRORS.md](ERRORS.md)。

暂停点为 **SMOL-005-RECOVERY-001 / RECOVERY-001.5 PRO_TO_S_CALIBRATION_NOT_VERIFIED / RECOVERY-001.9 MOCK_CLOSED_LOOP_BLOCKED**。未进入 SMOL-009。Demo V1 保持冻结、CLOSE-002 和 CLOUD-PAUSE-001 继续有效。未训练、租用 GPU、修改原数据或 π0 环境、操作实机、执行 Git Commit／Tag／Push。
