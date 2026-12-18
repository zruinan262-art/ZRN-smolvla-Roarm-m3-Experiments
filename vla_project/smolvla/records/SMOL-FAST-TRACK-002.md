# SMOL-FAST-TRACK-002 · DEMO-V1.5

恢复点为 SMOL-004.4 OFFLINE_CPU_VALIDATED。执行日期 2026-12-09（Asia/Seoul）。模式为 SYNTHETIC_RENDERED_RGB / STATIC_NO_ACTUATION。

## SMOL-005 · 动作映射审计

| 子项 | 状态 | 证据 |
|---|---|---|
| SMOL-005.1 | 已验证 | 固定版模型 config 及处理器记录与数据集 meta/info.json 均给出六维 State / Action，数据集有 27,418 帧 |
| SMOL-005.2 | 已验证 | RoArm-M3-S Xacro、SRDF Home、ros2_controllers.yaml。Arm 控制器使用前五个位置关节，夹爪由独立控制器管理 |
| SMOL-005.3 | NOT_VERIFIED | 缺少数据采集侧单位、符号、零位、绝对/增量语义、夹爪行程或指令尺度的标定证据 |
| SMOL-005.4 | 已验证 · 拒绝模式 | sim_adapter.py 会记录候选映射，缺证时对所有模型动作返回 MAPPING_NOT_VERIFIED |
| SMOL-005.5 | 已验证 · 非执行 | 静态测试涵盖形状、NaN / Inf、限位边界、步幅边界、状态同步、超时及 Reset 后旧代次拒绝。映射验收仍未通过 |

| 数据列 | ROS2 候选关节 | URDF 位置范围（rad） | SRDF Arm Home（rad） |
|---|---|---|---|
| base.pos | base_link_to_link1 | [-3.1416, 3.1416] | 0 |
| shoulder.pos | link1_to_link2 | [-1.5708, 1.5708] | 0 |
| elbow.pos | link2_to_link3 | [-1, 2.95] | 1.5708 |
| wrist.pos | link3_to_link4 | [-1.5708, 1.5708] | 0 |
| roll.pos | link4_to_link5 | [-3.1416, 3.1416] | 0 |
| gripper.pos | link5_to_gripper_link | [0, 1.5] | Arm Home 未定义 |

Xacro 的关节轴在各自局部坐标中均为 +Z，关节 origin 的 xyz 和 rpy 随关节不同。完整 origin 已输出到 preview.json。位置限位来自 Xacro。MoveIt joint_limits.yaml 对应条目未启用速度与加速度限制，本轮没有以此建立控制器的动态安全保证。

使用固定版训练 Parquet 对 27,418 个实际样本作假设检验。按列直接视作上述弧度属于未经证实的恒等映射。该方法使动作 16,000 帧、状态 8,789 帧至少一项越限。动作各列越限次数为 [0,11,4401,12,0,15860]，状态为 [0,7,3959,0,0,8657]，两者全为有限值。例如 elbow 动作最大 3.2551，超过 URDF 上限 2.95；gripper 动作最小 -0.0583，低于 URDF 下限 0。结果足以拒绝恒等映射。没有根据分布猜测转换系数。

## SMOL-006 · 双相机静态仿真

| 子项 | 状态 | 证据 |
|---|---|---|
| SMOL-006.1 | 已验证 | 查看 Episode 0 的 Front / Wrist 原始画面。Front 可见夹爪上方的机臂底座、糖果与纸盒，Wrist 为近距离夹爪视角 |
| SMOL-006.2 | 已完成 · 静态审计 | Demo V1 的 vision/mock_camera.py 和 camera.py 发布单一合成 RGB 摄像机、时间戳及 TF。Gazebo Classic 11.10.2 和 ROS 摄像机插件已安装，现有 RoArm-M3 .gazebo 模型无相机 sensor，Gazebo 传感器运行状态未验证 |
| SMOL-006.3–006.4 | 已验证 · 静态 | 独立 CPU 透视渲染，固定 Front 和置于静态夹爪后方的 Wrist。场景为单糖果、开口盒与桌面 |
| SMOL-006.5 | 已验证 · 接口 | 各路 640×480 RGB uint8，适配器输出 RGB float32 CHW [0,1]。同一步共享单调时钟快照，错配拒绝；真实相机标定和 Wrist 随运动更新未验证 |
| SMOL-006.6 | 已完成 | camera-comparison.png，训练示范和静态渲染各一对 |
| SMOL-006.7 | 已验证 · 接口 | 两路合成图像、固定任务文本与独立数值 State fixture 经原始前后处理输入真实微调模型 |

选择本地静态渲染是为了在执行门关闭时独立验证图像接口。前视糖果/纸盒布局和腕部夹爪能辨认，场景纹理、几何遮挡、外参与原始录像有可见差异。State fixture 未作训练状态标定，渲染与数值 fixture 共享测试快照编号；该编号没有物理校准含义。没有启动 Gazebo、ROS2 或真实控制器。

## SMOL-007 · 非执行链路

| 子项 | 状态 | 证据或阻塞 |
|---|---|---|
| SMOL-007.1–007.2 | 已验证 | Observation Adapter、固定 checkpoint 的 strict CPU load 及真实模型输出 |
| SMOL-007.3 | 部分完成 | 两个独立非实时诊断步，复用固定场景，均经过安全门 |
| SMOL-007.4 | 部分完成 | 合成 radian fixture 的位置限位及 0.05 rad 步幅诊断。碰撞检测引擎尚未接入，检查返回 COLLISION_CHECK_UNAVAILABLE |
| SMOL-007.5 | 已验证 · 单元测试 | Stop、Reset、代次隔离、无效动作和超时输出拒绝。30 s 诊断期限用于推理返回后拒绝，实时抢占与控制器联动未验证 |
| SMOL-007.6 | BLOCKED | 含低幅动作在内的一切动作执行等待映射验收 |
| SMOL-007.7 | 部分完成 | 图像、State fixture、Action 和拒绝结果均有证据。执行后反馈未验证 |
| SMOL-007.8 | BLOCKED | 完成两次连续非执行步；需要映射验收及碰撞检查后才能运行闭环运动 |

## SMOL-008 · 归档

CPU 严格加载耗时 25.098 s，进程峰值 RSS 2,565,064 KiB。两个诊断步分别耗时 7.258 s、7.131 s，原始与后处理动作块均为 [1,50,6]，全部有限。两次均返回 MAPPING_NOT_VERIFIED，控制器命令计数为 0。独立重复校验确认五个产物 SHA256 全部通过。

| 子项 | 状态 | 证据或阻塞 |
|---|---|---|
| SMOL-008.1 | 已完成 | 独立入口 run-sim-preview.sh |
| SMOL-008.2 | 部分完成 | 真实模型推理和权限拒绝已记录，仿真运动执行为零 |
| SMOL-008.3 | 已完成 · 非执行 | 双相机图片、未执行动作曲线、耗时及拒绝决策 |
| SMOL-008.4 | BLOCKED | 闭环无动作，因此无闭环演示视频 |
| SMOL-008.5 | 已完成 · 非执行 | 适配器 6 个测试通过，预览输出 SHA256 校验 |
| SMOL-008.6 | 已完成 | 本报告、进度和错误记录 |

从工作区运行以下命令。test 运行单元测试，preview 执行一次全新的静态诊断并保存 SHA256，verify 校验保存的文件。preview 拒绝覆盖现有归档目录。

```bash
bash vla_project/smolvla/scripts/run-sim-preview.sh test
bash vla_project/smolvla/scripts/run-sim-preview.sh preview
bash vla_project/smolvla/scripts/run-sim-preview.sh verify
```

源码及档案位于 `~/roarm_ws/vla_project/smolvla/`。证据位于 `/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-FAST-TRACK-002/`，包含 `preview.json`、`camera-comparison.png`、两路 `synthetic-*.png` 与 `unexecuted-action-curves.png`。校验清单为 `manifests/SMOL-FAST-TRACK-002-outputs.sha256`。

## 云端状态与暂停点

CLOUD-PAUSE-001 继续有效，原实例 00000000 已删除且计费停止（USER_CONFIRMED）。完整磁盘备份为 NOT_VERIFIED。后续 GPU 计算需要新环境及独立授权，本轮无付费 GPU、训练、实机、控制器或 Git 写操作。冻结 Demo V1 及原 π0 环境未修改，主线仍停在 CLOSE-002。

暂停点为 **SMOL-FAST-TRACK-002 / SMOL-005.3 ACTION_MAPPING_NOT_VERIFIED / MOCK_CLOSED_LOOP_BLOCKED**。所有可执行的静态和非执行验证已结束，SMOL-009 未启动。
