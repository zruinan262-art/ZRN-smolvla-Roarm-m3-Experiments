# CALIB-SEARCH-001 · 独立标定证据验收

日期 2026-12-09（Asia/Seoul）。实际控制命令 **0**。

## CALIB-SEARCH-001.1 · 恢复与环境核对

读取 DAY-CLOSE-20261209-001、SMOL-005-RECOVERY-003、ERRORS 和当日日志。起点为 `SMOL-005-RECOVERY-003 / RECOVERY-003.8 / BLOCKED_EXTERNAL_CALIBRATION_EVIDENCE / ZERO_COMMANDS`。CALIB-SEARCH-001 此前没有独立验收。工作区分支 `ros2-humble`、HEAD `154d50b3c7e18689b1388a54c65a18a3b4bb0258`、冻结 Tag 解引用 `ceeda4f440eba004cb675a566b88c5091695d7a4`，与交接记录一致。仅在本专项使用 AUTO-DEV-001。使用 Python 3 标准库做 CPU 静态核对。F 盘旧产物可读，默认沙箱的 F 挂载为只读。

## CALIB-SEARCH-001.2 · 固定版本与检索范围

| 来源 | Revision | 许可与检索范围 |
|---|---|---|
| [KJA88 当前树](https://github.com/KJA88/RoArm-M3/tree/fbfde0ccab4f819f00cd0fcb2a1c92f9943d5e05) | `fbfde0ccab4f819f00cd0fcb2a1c92f9943d5e05` | MIT。196 树条目无截断。公开 Git 可达历史 113 提交 |
| [KJA88 历史树](https://github.com/KJA88/RoArm-M3/tree/2335ef3ed29506334a19b5521605b15338216cc6) | `2335ef3ed29506334a19b5521605b15338216cc6` | MIT。保留重组前版本。重组提交 `f29d3a3cee9a1d1ab6cab0f1ca0074e0780f9955` 移除旧路径 |
| [AimeeCloud](https://github.com/aimeesmallbeck/AimeeCloud/tree/f23dc4059ccf16aaf7ae9f310fc237c39077dd7c) | `f23dc4059ccf16aaf7ae9f310fc237c39077dd7c` | README 声明 GPL-3.0-or-later，第三方例外另计。GitHub 自动许可字段为空。740 树条目无截断 |
| [GHOST](https://github.com/ghostpai/ghostpai.github.io/tree/768bddde76ea1709f50eb0af94cfdc82481a8b45) | `768bddde76ea1709f50eb0af94cfdc82481a8b45` | 228 树条目无截断。核对范围内许可未确认，公开可读，按 NOASSERTION 记录 |

GitHub API `commits` 和递归 `git/trees` 固定提交和路径，`git log --all --name-status` 核对 KJA88 文件迁移，raw URL 按 Revision 读取小文件。下载内容校验 Git Blob SHA-1，另外记录 SHA256、大小、路径和许可。AimeeCloud 与 GHOST 的缺失结论限于所查树和明确列出的路径查询。

## CALIB-SEARCH-001.3 · 文件与标定来源

| 文件 | 存在、型号及来源 |
|---|---|
| `runtime/core/calibration/planar_calib.json` | KJA88 当前树。L1/L2/L3 为 236/145/175 mm，X0/X1/Z0 为 −30/−13.3/0 mm，两偏移字段均为 0。当前项目标题覆盖 S/Pro，仓库描述偏 Pro，文件没有单机证明、固件版本或原始拟合数据。 |
| `planar_calib.json`、`roarm_fit_planar.py`、`roarm_collect_samples_safe.py` | KJA88 历史根目录。同版本系统日志标注 M3-S。旧两连杆拟合 L1/L2 为 238.839/316.731 mm，肩/肘偏置 +0.126072/−0.085031 rad。求解用 T1051 的 x/z 和 s/e 反馈，拟合固件内部坐标。公开可达历史未找到 `samples_safe.csv`，无法独立复算该拟合。当前 JSON 模型结构和偏置与历史示例有差异。 |
| `calibrated_dh.json` | KJA88 历史根目录。旧 DH 数组，六个 theta_offset 为 0。文档将 DH 流程列为历史方案，无法确认设备固件版本和逐轴实测零位。 |
| `roarm_arm_characterization_CALIBRATED.json` | KJA88 历史根目录，内部版本 1.1，明确标注 M3-S。内容是 T1051、试验姿态和拟合方法日志。固件版本未知。当前树还保留 v1.2 的 `docs/02_NOTES_INTERNAL/roarm_kinematics_control_log.json`。 |
| `roarm_gripper.py`、`gripper_sweep.py` | KJA88 当前树 `lessons/01_trajectory_and_gripper/`。前者记录人工角度估计，后者提供扫掠和人工记录流程。同库还有 `runtime/core/calibration/gripper_map.json` 和 `joint_limits.json`。夹爪脚本及表未绑定具体机器序列和固件。 |
| `calibration_measurements_2026-05-11.md` 及根目录三个 `calibration*.yaml` | AimeeCloud，文档明确为 Pro，使用 Orbbec、ESP32 chaser 与 STM32 bridge。记录像素、五组原始位置和相机到平面抓取点的仿射关系。 |
| `roarm_m3_calibration.yaml` | AimeeCloud 集成指南里的目录规划名称。三个固定树均无此 basename。AimeeCloud 根、集成指南路径及 `src/` 下相应路径的 GitHub 提交查询为空。存在另一个 `src/aimee_lerobot_bridge/config/roarm_m3_config.yaml`，内容为参数与软限位。 |
| STM32 和 ESP32 | AimeeCloud 的 `src/aimee_firmware/stm32_trajectory_engine/stm32_trajectory_engine.ino` 86–157 是 IK 到原始 tick 的实现；`src/aimee_firmware/esp32_chaser/esp32_chaser.ino` 22–36、55–59、77–81、112–126 是总线映射、肩舵机反向补偿和原始读回。chaser 没有弧度解码。固件按源码 Revision 固定，部署二进制版本未验证。另一个 HTTP 驱动自述 Pro 固件 v3.x，与 chaser/STM32 是不同接口，具体子版本未知。 |
| GHOST `ref_roarm.json`、`ramp_elbow.csv`、`ramp_gripper.csv` | Pro。占位参考参数与独立运动日志。肘轨迹 115 行，q_elbow 列范围 0.4541–2.6507；夹爪 112 行，−0.04755–1.58614。CSV 的 q 列可用于观察日志尺度，缺原始 tick、夹指距离、安装零位和采集驱动。 |

## CALIB-SEARCH-001.4 · 六轴对照

tick 尺度 `k=2π/4096=0.00153398078788564 rad/tick`。表中“参考”指代码坐标；本机 M3-S 六轴的物理零位和正方向逐轴实测均未验证。官方固件行为引用 RECOVERY-002.1 已审计的 0.84，ZIP SHA256 为 `a28247fee0bbb65cc034ff206031b8700d2b1ec8e3a1fa4b1a5a7365c55f1a57`，本轮沿用该档案。

| 轴 | Waveshare 0.84 wire 编码器约定 | AimeeCloud Pro STM32 / chaser | 通用 URDF / ROS2 |
|---|---|---|---|
| J1 Base | 中位参考，tick 增大时 wire 角减小 | `(2047−p)k` | 局部 +Z，ROS2 位置按同一顺序送入 SDK |
| J2 Shoulder | 中位参考，主动轴正向，另一只肩舵机反向 | `(p−2047)k`。chaser 在反向 tick 上减启动时测得的双舵机偏差 | 局部 +Z，通用模型一个肩旋转自由度 |
| J3 Elbow | 1024 tick 命令参考，正向。反馈以中位为中心后包含 +π/2 | `(p−1024)k` | 局部 +Z，范围 [−1,2.95]，SRDF Home 1.5708 rad |
| J4 Wrist | 中位参考，tick 正向 | `(p−2047)k` | 局部 +Z |
| J5 Roll | 中位参考，tick 反向 | IK 固定 2043 tick，固定姿态本身无法确定该栈的角度零点或旋转符号 | 局部 +Z |
| J6 Gripper | 原始舵机轴角 `p·k`，递增趋向闭合；0.84 命令限幅 700–3396 tick | STM32 按请求宽度编码，宽度增大时 tick 减少。闭合/张开端 2061/853 tick | 局部 +Z，0 为闭合，1.5 为张开。ROS2 经 SDK 对 J6 使用 `π−q` |

ROS2 官方驱动按名称取六维位置；官方 SDK 的 M3 弧度通道将 J1–J5 原样传入通信层，J6 取 `π−q`。这是软件约定，通用 Xacro 的关节坐标、原点、链接长度和 SRDF 端点可追溯至 RECOVERY-002.1。KJA88 的肩原点平面模型与 AimeeCloud 从基座计入 0.12606 m 的模型使用不同任务坐标；两者之间及 GHOST 实机到 URDF 的完整空间变换未测得。

M3-S 和 Pro 同为 5 关节加夹爪、七只总线舵机、12 位磁编码器和 ESP32。M3-S 约 973.5 g，Pro 约 1020.8 g；官方商品页指明 Pro 有五只金属 ST3235，英文 Wiki FAQ 仍写 ST3215。保留型号说明冲突。AimeeCloud 增加 STM32 运行 IK 和插值属于第三方控制架构。型号级机械零位、独立几何、速度、回差及夹爪行程的可迁移性未验证。[Waveshare 产品页](https://www.waveshare.com/product/robotics/robot-arm-control/roarm-m3.htm) [英文 FAQ](https://www.waveshare.com/wiki/RoArm-M3) [M3-S 通信文档](https://www.waveshare.com/wiki/RoArm-M3-S_Robotic_Arm_Control) [通用 ROS2 固定树](https://github.com/waveshareteam/roarm_ws/tree/40dbd84b553695212fab713e8465f817ba95454d)

## CALIB-SEARCH-001.5 · J3 与 J6 专项

- **J3。** 以 2048 为整圈中位的表达式 `(p−2048)k+π/2` 与 `(p−1024)k` 等价，4096 个整数 tick 的最大浮点差 8.88e−16 rad。已经采用后一表达式的弧度值再减 π/2 会改用中位中心。AimeeCloud 的 `pitch=w+alpha+beta−π/2` 是多关节合成的工具姿态公式。ESP32 源码按 ID 11–17 读取，七列中第 3 列为从动肩，第 4 列才是 J3；首条记录 J3 为 2133 tick，折合约 1.701185 rad。KJA88 历史日志的近竖直姿态 e≈0 与通用 SRDF Home 的 1.5708 各自标记不同来源的姿态，缺少成对观测来判定跨机装配偏差。
- **J6。** 官方文档约 1.08–3.14 rad，wire 值下降张开。KJA88 的操作预设 1.6 rad 对应约 90° 开口，2.8 rad 对应约 20°，3.2 rad 近捏合；这些角度为人工估计。AimeeCloud STM32 对宽度请求 ≤5 mm 输出 2061 tick，≥75 mm 输出 853 tick，中段使用 `2061−15100·width_m` 后截断。端点舵机角差约 1.85305 rad（106.17°）；测量文档中的 20/80 mm 是关闭/张开请求预设。缺实测夹指间距和贯穿行程的几何验证。其 C++ bridge 另含不同宽度编码，不能将两个分支合成一张校准表。GHOST 没有匹配的毫米开度配对。

## CALIB-SEARCH-001.6 · 候选与回归门

接纳三项局部软件关系供离线解释：J3 以 1024 tick 为参考、ROS2 SDK 的 J6 软件角与 wire 角互换、AimeeCloud 自有 STM32 宽度请求到 tick。跨型号候选接纳数 **0**。历史 planar 偏置拟合的是 M3-S 单一系统的固件反馈，AimeeCloud 实测属于另一 Pro 与自定义固件，GHOST 的数据没有同一姿态的原始编码器和目标 URDF 角。现有资料无法构成数据集→目标 M3-S 的六轴证据链。

新增全量静态回归 **已跳过**，本轮处理 0 Episode、0 帧。沿用固定数据集 Revision `b0f360f313dec836d91c4cdc6e825f6b14c29891` 的历史 72 Episode、27,418 帧。RECOVERY-002 中通用 URDF 越限 State/Action 帧数为恒等 8,789/16,000、J3 额外减 π/2 为 8,657/15,860、J6 取 π−q 后直接当 URDF 值为 27,418/27,418。旧清单四个产物 SHA256 全部通过；以上为历史结果。

## CALIB-SEARCH-001.7 · 产物与复核

以 `python3 vla_project/smolvla/scripts/calib_search001.py SOURCES SOURCE_INDEX` 校验 40 个公开文件并输出静态分析。脚本只读取本地文件，解码五条公开七列记录、比较 J3 两种表达式、统计两个 GHOST ramp 的 q 列。结果见 `static-audit.json`；固定来源、路径、许可与两种哈希见 `source-index.json`；检索与历史证据见 `tree-audit.json`、`aimee-path-history.json`、`kja-history.txt`；既有回归校验见 `prior-regression-verification.txt`。存储状态见本档案末尾。

## CALIB-SEARCH-001.8 · 验收与停止

公开检索、来源鉴别和静态交叉核验已完成。GHOST 的实机采集器及固件版本、同姿态的源 tick/通信角/目标 URDF 角、目标机械臂逐轴物理零点/方向、夹爪距离及整机路径安全仍未验证。闭环前置条件未满足。

精确暂停点 **CALIB-SEARCH-001 / CALIB-SEARCH-001.8 / CLOSED_INSUFFICIENT_CROSS_MODEL_CALIBRATION_EVIDENCE / ZERO_COMMANDS**。原执行门仍停在 **SMOL-005-RECOVERY-003 / RECOVERY-003.8 / BLOCKED_EXTERNAL_CALIBRATION_EVIDENCE / ZERO_COMMANDS**。本专项结束，AUTO-DEV-001 停止推进。SMOL-009 和 CLOSE-002 未启动，CLOUD-PAUSE-001 有效。

## 存储与最终校验

- 标定资料和源码位于 `/mnt/f/VLA_Resources/SmolVLA/calibration/CALIB-SEARCH-001/sources/`。
- 实验和清单位于 `/mnt/f/VLA_Resources/SmolVLA/outputs/CALIB-SEARCH-001/`。
- 默认沙箱 F 盘写入返回只读。经一次限定目录的归档审批完成复制，目标盘 `sha256sum --strict -c` 通过 40 个源文件和 8 个实验文件条目。
- 本轮无实际控制命令、训练、云端实例操作或 Git 提交、打标签及推送。
