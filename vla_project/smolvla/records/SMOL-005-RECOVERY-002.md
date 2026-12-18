# SMOL-005-RECOVERY-002

恢复点为 RECOVERY-001.5 PRO_TO_S_CALIBRATION_NOT_VERIFIED。路线 A 和 B 均只运行诊断，数据集回放与真实模型闭环控制命令均为 0。

## RECOVERY-002.1 · 官方型号和固件

| 项目 | M3-S | M3-Pro | 证据范围 |
|---|---|---|---|
| 自由度及驱动 | 5 关节 + 夹爪，ST3215×6、ST3215-HS×1 | 5 关节 + 夹爪，ST3235×5、ST3215×1、ST3215-HS×1 | 官方中文规格。英文 FAQ 将 Pro 金属壳写为 ST3215，与中文规格冲突；保留冲突 |
| 质量和工作范围 | 973.5±15 g，工作空间直径约 1 m | 1020.8±15 g，工作空间直径约 1 m | 同一规格表，共用产品尺寸章节；未提供型号独立几何标定 |
| 描述包 | 通用 roarm_m3 | 未找到独立且绑定 Pro 的官方版本 | 官方 ROS2 固定树只有 roarm_m3，不足以证明 Pro 的关节框架与碰撞几何 |
| 角度、速度及零位 | 通用 URDF 六旋转关节，局部 +Z；arm SRDF Home 肘 1.5708 rad；速度参数未配置有效物理上限 | 型号与单机的绝对零位、正方向及速度曲线 NOT_VERIFIED | 通用固件的 tick 公式是软件表示，实机单独的校准仍缺证据 |

官方 Waveshare ROS2 仓库固定 commit `40dbd84b553695212fab713e8465f817ba95454d`，完整递归树核对无独立 Pro 描述。工作区的 20 个 M3 文件（8 个 STL、Xacro、SRDF、控制与限制 YAML）与官方 Git Blob SHA 逐文件一致。采用已有本地副本，只在独立目录生成 xacro 展开结果，避免重复拷贝。官方路径 `src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro` 165–235 给出轴与限位（例如 J3 原点 [0.236815,0.030002,0] m、range [-1,2.95]，J6 range [0,1.5]）。237–241 给出 link5 到 TCP 0.115428 m。SRDF 19–38 定义 Home 及夹爪 close=0/open=1.5；45–56 定义允许碰撞矩阵。URDF 有一个可动 gripper_link 碰撞体，未独立建模并校验两夹指扫掠。

官方固件包 `RoArm-M3_example_20260701.zip`，10,305,860 B，SHA256 `a28247fee0bbb65cc034ff206031b8700d2b1ec8e3a1fa4b1a5a7365c55f1a57`。只读解析，没有刷写。RoArm-M3_example.ino:63 版本 0.84。RoArm-M3_config.h:86–99 和 101 起记录伺服 ID、4096 ticks/圈和系列机构长度。RoArm-M3_module.h:35–64 的 calculatePosByRad 与 calculateRadByFeedback 给出 2π/4096、J1/J5 反向、J2/J4 的中位偏移、J3 的 π/2 反馈偏移、J6 的原始轴角。326–340 使用一对相反 tick 的肩舵机。353–360 J3 以 1024 ticks 为命令参考，饱和到 1024–3071。396–401 J6 位置命令限制 700–3396 ticks。625–642 给出各关节反馈。json_cmd.h:26–29、49–65 定义 T102 弧度目标、T105 反馈和 T106 夹爪，夹爪示例约 1.57 rad 松开、3.14 rad 抓紧。上一轮记录的 SDK `π−q` 是软件角到固件夹爪角的转换依据，无法直接用作 GHOST 数据到通用 URDF 的标定。

公开固定来源：[Waveshare 中文规格](https://docs.waveshare.net/RoArm-M3/)、[英文 FAQ](https://www.waveshare.com/wiki/RoArm-M3)、[固定 ROS2 树](https://github.com/waveshareteam/roarm_ws/tree/40dbd84b553695212fab713e8465f817ba95454d)、[固件压缩包](https://files.waveshare.com/wiki/RoArm-M3/RoArm-M3_example_20260701.zip)、[SDK 仓库固定版本](https://github.com/waveshareteam/waveshare_roarm_sdk/tree/d9893632aa7f5a9cb283136ab024faf3143ea7db)。

## RECOVERY-002.2 · GHOST 固定树

延用 `768bddde76ea1709f50eb0af94cfdc82481a8b45`。原 Episode 33 匹配档案保持原样：240 条六维 cmd 与该 Episode 全段吻合，最大偏差 4.982e-7。emmibs/index.html 265–283 标注真机 Pro、遥操作数据和同一模型。emmibs/phi/phi.js:33–39 是可视评分端，从 cmd_* 读取命令；注释说 replay 是 radians，代码实际按数值是否超过 2π 选择弧度与角度处理。该文件无硬件发送、标定或装配逻辑。公开回放的 cmd 和 sent 在匹配的 240 行一致，无法从日志确认此列记录前或记录后的固件转换。没有找到该数据集采集器、重放发送器、工作臂固件配置或相机外参。ref_roarm.json 自标 placeholder。已知训练演示是糖果与开口盒，Front 俯视场景，Wrist 近距离包含夹爪，挂载和标定 NOT_VERIFIED。

## RECOVERY-002.3–002.5 · 路线 A 与 B

路线 A 优先审计。可信官方 Pro 专用模型不可用。通用 M3 仅作为静态诊断模型，MoveIt 加载七个有碰撞几何的链接，FK 双相机快照通过。独立 Pro 仿真、Pro FK/速度标定、夹爪开合尺度及数据集到 Pro 仿真关节的映射仍受阻。原生源域命令尺度和绝对目标语义得到公开重放、评分端文档与编码器网格共同支持。

路线 B 的六维候选顺序为 base→base_link_to_link1，shoulder→link1_to_link2，elbow→link2_to_link3，wrist→link3_to_link4，roll→link4_to_link5，gripper→link5_to_gripper_link。Pro 到 S 的每列物理方向、零位和夹爪行程均为 NOT_VERIFIED。已筛查 72 Episode、27,418 帧。三种仿射候选正逆向的数值往返误差均为 0。数值可逆性不提供真实标定结论。

| 静态候选 | 通用 URDF 越限 State / Action 帧数 | 如按固件 0.84 wire 限制判断 State / Action 帧数 |
|---|---:|---:|
| 数据数值直接作为关节角 | 8,789 / 16,000 | 27,380 / 27,379 |
| 在 J3 再减 π/2 的对照 | 8,657 / 15,860 | 27,380 / 27,379 |
| J6 用 π−q，其余维原样 | 27,418 / 27,418 | 8 / 2,437 |

每项是全量比较中的至少一个维度越限计数。J3 的 π/2 已出现在固件编码器反馈变换中，若再直接减一次缺乏依据。J6 取 π−q 后固件角域越限更少，直接送入通用 URDF 则全部越限。该现象支持区分 wire 坐标和仿真关节坐标。未裁剪、缩放或扩大限位。实际行程、耦合及标定后的正式双向转换仍未通过。

## RECOVERY-002.6–002.9 · 安全与验收

独立 C++ 审核用 MoveIt 2.5.10/FCL、通用官方 M3 URDF 网格和原 SRDF 允许碰撞矩阵，无 ROS 节点、规划器或控制接口。逐段以最大 0.002 rad 关节步长采样含端点，以 0.1 rad/s 作诊断上限。低幅桌面上方路径通过（21 点）；速度及位置违规分别拒绝；抬高桌面时识别夹爪碰撞；端点清空的障碍路径第 195 个样本检出内部碰撞；折叠关节姿态检出自碰撞。此为离散诊断，采样间碰撞、Pro 专属几何、两指独立扫掠和运行时授权接线未验证。上一轮的 Stop、Reset、超时、过期观测测试及适配器回归共 13 项通过。

腕部相机诊断使用通用 M3 的两个合成 FK 状态。Wrist 相机移动 30.88 mm、画面变化 117,201 像素，Front 画面保持固定。静态渲染场景未模拟机械臂连杆运动或执行后反馈。RECOVERY-002.7 DATASET_REPLAY 和 RECOVERY-002.8 真实模型闭环均未解锁，两条路线控制命令均为 0。未制作回放或闭环视频，也未重跑离线 CPU 推理。

从工作区运行 `bash vla_project/smolvla/scripts/run-recovery002.sh diagnose` 可构建并在全新归档目录执行诊断。运行 `bash vla_project/smolvla/scripts/run-recovery002.sh verify` 校验四个产物。F 盘路径 `/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-005-RECOVERY-002/`。包含 mapping-candidates.json、collision-audit.log 及 wrist-fk-fixture.json/png。独立代码位于 SmolVLA 的 scripts 和 collision_audit 目录。错误见 [ERRORS.md](ERRORS.md)。

暂停点 A 为 **RECOVERY-002.3 PRO_NATIVE_DESCRIPTION_AND_CALIBRATION_NOT_VERIFIED**。暂停点 B 为 **RECOVERY-002.5 PRO_TO_S_MAPPING_NOT_VERIFIED**。共同执行门在 **RECOVERY-002.7–002.8 BLOCKED / ZERO_COMMANDS**。保持 Demo V1 冻结、CLOSE-002、CLOUD-PAUSE-001。未启动 SMOL-009、实机、训练、付费 GPU 或 Git 写操作。
