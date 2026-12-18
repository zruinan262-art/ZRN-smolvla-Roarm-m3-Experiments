# VLA-M3S-V1 · 红球放入左侧白框 · 2026-12-16

## M3S-002.1-RESUME-001

2026-12-16 22:39 KST 恢复原厂基线。前次 J6-002 已稳定，开夹总角约 43.86°。系统 Python 缺 aiohttp，改用 Waveshare 环境。项目目录下运行 `PYTHONPATH=/usr/lib/python3/dist-packages ~/vla_envs/waveshare/bin/python -B smolvla/scripts/m3s_v1_observe.py /mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/live.pAyRn9/latest-frame.jpgbox`，读取一帧六轴反馈及更新的原图。六轴与 J6-002 最后一帧一致，无告警，主机接收差 78.135 ms，仅供静态配对。正式 ROI 内球心约 (587,750) px，位于桌面，目标为上方白框。单帧无法核实球心相对底座的毫米位置及球底是否有托圈。[原图](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.hi8z098o/raw.jpg) · [六轴](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.hi8z098o/observation.json)

在 m3s/offline 用 python3 调用 audit_v1.sample_path、run_geometry 和 geometry_summary，保持其余五轴，J6 模型角取 π−g，J5 从 +19.34° 到 0°。69 点未检出越限、出界、场景碰撞或严格自碰撞。网格最高 378.34 mm。名义 4 秒均速 0.0844 rad/s 低于离线 0.1 rad/s 阈值，未验证实机峰速。白框和线缆未包含在五箱模型内。等待分段试动确认。无运动请求，未重跑推理，模型执行锁定。[路径结果](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.hi8z098o/j5-neutral-offline.json)

任务文本 `Put the red ball into the left basket.`。用户确认 CAM-001 画面中上方、靠近夹爪的白框为物理左框。沿用 AUTO-DEV-001、FAST-DEV-001 和单摄像头 MVP。暂停于 `OFFLINE_PREDICTED / BLOCKED_PRO_TO_S_MAPPING_AND_COLLISION_REVIEW / ACTION_MAPPING_LOCKED`。

## 现场观测

- 重连后使用原地址 `192.0.2.113`。两帧被动六轴反馈一致，未见过流、过温及电压告警。设备字段 `b,s,e,t,r,g` 为 `[-0.033747577, 0.003067962, 1.618349731, -0.003067962, -0.007669904, 3.141592654]` rad。
- 当前 Codex 调用 Windows PowerShell 返回 `UtilBindVsockAnyPort:317: socket failed 1`。随后从正在运行的 CAM-001 发布会话 `live.pAyRn9` 接入递增帧，DirectShow 的原生输入为 1920×1080 MJPG，实测解码也是 1920×1080。该会话继续预览。可从用户自己的 WSL 终端运行 `bash ~/roarm_ws/vla_project/m3s/camera/fast_track_003/live.sh --keep-open --capture-size 1920x1080 --mode raw` 启动同一入口。当前 Codex 没有 Windows 宿主执行权限，可以读取 F 盘的预览帧。
- 正式 ROI 自动从 F 盘加载为原图 XYWH `[800,4,1088,1055]`。人工复核实际归档图显示红球、两个白框和机械臂。保留完整原图供审计，单路 SmolVLA 输入使用该 ROI 的原像素。主机读帧与关节反馈接收相差 22.897 ms，曝光与控制器采样时钟未对齐。
- F 盘保存 [原始 JPEG](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/raw.jpg)、[状态与时间戳](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/observation.json) 和 [相机协商](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/live.pAyRn9/preview.start.json)。

## 模型与限位审核

使用既有糖果抓放 checkpoint `e5c7ba30…` 和原前后处理器，严格从本地快照加载。两次使用同一原图 ROI、指令、真实六轴来源和随机种子，改变模型输入的 J6 解释。两次输出形状均为 `[1,50,6]`，动作全为有限数。原始输出经 checkpoint 反归一化回 Pro 数据集数值尺度。20 Hz 为源数据节拍，50 步名义覆盖 2.5 秒。CPU 前向及处理耗时分别为 5.697 s 和 5.807 s。单张静态图像的预测未给出红球抓放成功或左右语义区分证据。[完整预测、输入哈希与关节限位](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/offline-prediction.json)

| 模型输入假设 | J6 状态与训练分布 | J6 输出范围 | 若源动作恒等解释为 URDF 角 | 若源动作 J6 经 `π−q` 后解释为 URDF 角 |
|---|---|---|---|---|
| 直接传入原始 wire 值 | 3.1416，偏离均值 +10.11σ，超过最大值 1.1290 | 1.2005 至 1.6080 | 6/50 帧 J6 越限 | 50/50 帧 J6 越限 |
| 仅按 S SDK 关系换算输入 J6 | 约 0，−0.90σ，六轴处于源训练逐列极值内 | 0.0933 至 0.7023 | 0/50 帧越限 | 50/50 帧 J6 越限 |

源列顺序为底座、肩、肘、腕俯仰、腕滚转、夹爪。源数据支持类似弧度的绝对位置目标解释。方向和零点的已知证据限于官方接口约定：Xacro 六轴均用各局部 +Z，J1–J5 在 S SDK 的弧度路径原样传入，J6 取 `π−g`，SDK 位置增大对应张开。J3 源侧候选的 1024 tick 参考与固件中位加 π/2 的表达式等价。目标 Pro 数据采集接口、S 安装后的逐轴正方向与物理零位、源／目标夹爪开度曲线仍缺配对证据。S 侧 J6 关系能解释当前状态尺度偏差，动作反向映射仍未接纳。保留 [既有来源和动作统计](SMOL-005-RECOVERY-001.md) 与 [跨型号校准审核](CALIB-SEARCH-001.md)。

## 碰撞与首次低速验证准备

以官方 Xacro／SRDF 的七个碰撞连杆、归档 590 mm 上隔板和五个桌柜障碍进行复核。仅在诊断中将静止 wire 的前五轴视为模型角、闭合 J6 取模型零位，将第二次预测按恒等假设送入离线检查。静止起点、首个预测点、末个预测点均在模型位置界限内，三者仅报告 `base_link ↔ table` 接触。首段在采样点 0 被拒绝。历史模型基准下底座网格底面约低于桌面 1 mm，须按实物安装面确认接触性质。柜体模型仍缺实际夹具、两个白框和线缆的几何包络。现场物理断电可达与底座固定沿用上轮用户确认。此前只验证了主机会话断开锁存，固件运动中停止和真实 Wi-Fi 失联表现待验。[本轮碰撞证据](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/collision-review.json) · [现场验收](../../m3s/records/ACCEPTANCE.md)

下一步先补实际底座支撑面与桌面基准、夹具／篮框／线缆轮廓，并为 M3S-002 建立每轴真实参考姿态、正方向与夹爪开度证据。需要试动时应另行授权。随后针对已映射候选验证整机净空、限位、低速限制和停止链路。首次软件试动采用单轴、短程、空载的低速验证，范围待前述证据确认，运动开始仍需用户明确授权。本轮发送运动指令 0 条。

## 复现

以下路径以项目根 `~/roarm_ws/vla_project` 为工作目录。第一条从 Wi-Fi 被动读取两帧，8 s 超时。第二条从活动 mailbox 和真实遥测保存原始观测。第三条使用本地 SmolVLA 和用户确认的上方白框生成离线诊断，保留既有文件。第四条使用模型顺序的六轴弧度计算起点碰撞，无 ROS 控制节点。

```bash
~/vla_envs/waveshare/bin/python -B m3s/readonly_state.py 192.0.2.113 --samples 2 --timeout 8
~/vla_envs/waveshare/bin/python -B smolvla/scripts/m3s_v1_observe.py ACTIVE_LATEST_FRAME_JPGBOX
HF_HOME=/mnt/f/VLA_Resources/SmolVLA/cache/huggingface HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 CUDA_VISIBLE_DEVICES='' \
  smolvla/env/bin/python -B smolvla/scripts/m3s_v1_predict.py NEW_OBSERVATION_FOLDER --left-basket upper
bash m3s/offline/run_scene_check.sh -0.033747577 0.003067962 1.618349731 -0.003067962 -0.007669904 0
```

## VLA-M3S-V1.1 · WORKSPACE-001.5 与整段轨迹审核

### 支撑基准和静态净空

用户确认底座本体直接贴桌，原装夹具从桌板下方固定。D7 桌板厚 28 mm，D5 隔板下表面高 590 mm，D8 同姿态顶部净空 220 mm，现场最高点由此为 370 mm。D9 根据最新正面尺子照片估算为约 130 mm，先前约 120 mm 已保留为历史估算。两帧新被动六轴反馈与归档图像的六轴值完全一致，间隔 1.041 s，无设备告警。用户明确确认测量时保持同一姿态。[工作空间尺寸](../../m3s/records/HARDWARE.md#workspace-0015--安装基准与碰撞几何复核--2026-12-16) · [六轴、网格哈希及计算证据](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/workspace-001.5-static.json)

官方 STL 底面有八个唯一最低顶点，局部 Z 约 −71.1 mm，collision origin 为零，STL 以 0.001 缩放。官方固定关节 Z=70.1 mm，旧场景因此让底座进入桌面约 1.0 mm。当前离线场景保持桌面上表面 `world z=0`、桌面中心 Z=−14 mm、下表面 Z=−28 mm；将固定 `base_link` Z 改为名义 71.1 mm。使用项目加载时的定位参数，官方 Xacro、网格尺寸与碰撞矩阵未更改。对齐后起点未报告底座与桌面碰撞。离线对照的全零姿态仍检出 `link5` 和 `gripper_link` 与隔板碰撞，另一姿态仍检出 `link4`、`link5` 碰桌。[离线模型入口](../../m3s/offline/README.md) · [MoveIt 碰撞检查](https://moveit.picknik.ai/humble/doc/examples/planning_scene/planning_scene_tutorial.html)

按同一六轴反馈做静态 FK，暂以 J1–J5 原厂 wire 角作为模型角，J6 取闭合参考。肩轴中心为 123.059 mm，较最新 D9 约低 6.9 mm。D9 只用于交叉核对，模型几何沿用直接落桌关系和官方尺寸。碰撞网格最高点为 `link4` 的 378.7 mm，模型顶部净空 211.3 mm，比现场 D8 少 8.7 mm。模型 `link2` 的最高点为 369.9 mm，现场最高点部件和尺子误差尚未记录，不能据此替代实际最高点。该偏差留作模型与实物误差记录，原厂连杆长度保持。侧壁和后壁的静态名义投影距离为左 339.2 mm、右 379.2 mm、后 171.9 mm，来自柜体五箱模型内表面。实际侧壁是否与桌边齐平、D6 台面缺口形状及障碍包络仍待核对。白框已知外尺寸约 140×100×60 mm，缺柜体坐标下的位置与边界。夹具已确定主要在桌板下方，缺台面和柜边外凸包络。线缆余量与随关节转动的扫掠仍待现场确认。

### Pro→S 接口和动作语义

| 轴与源列 | S Wi-Fi 字段 | S 已知软件接口及数值 | 仍缺的物理配对证据 |
|---|---|---|---|
| J1 `base.pos` | `b` | 原厂固件示例中，编码器 tick 增大时 wire 值减小。S SDK 弧度通道原样传递。 | Pro 与 S 实际底座零方向及旋转符号 |
| J2 `shoulder.pos` | `s` | 原厂示例的主动肩轴为正向，从动肩轴反向补偿。S SDK 弧度通道原样传递。 | 两机参考姿态的肩轴角、零点与方向 |
| J3 `elbow.pos` | `e` | 原厂示例编码器角以 1024 tick 为参考，与 2048 中位后加 π/2 等价。通用模型 Home 为 1.5708 rad。 | 源采集端是否采用同一参考，S 的实际机械零点 |
| J4 `wrist.pos` | `t` | 原厂示例以中位为参考，正向编码。S SDK 原样传递。 | 源与目标的腕俯仰零位、符号 |
| J5 `roll.pos` | `r` | 原厂示例以中位为参考，tick 增大时 wire 值减小。S SDK 原样传递。 | 实物滚转正方向与对应零位，规划为首次验证轴 |
| J6 `gripper.pos` | `g` | S wire 为舵机弧度，SDK 执行 `π−g`，模型 0 为闭合。 | Pro 源夹爪单位、开合约定及两台机器的角度到实际夹指间距 |

训练源的六维列顺序与目标语义顺序对应。源动作落在 2π/4096 的编码器弧度网格，既有 Pro 重放验证支持绝对位置目标序列解释。50 帧是目标位置序列，有限差分只用于审核。方向、偏置、物理限位和夹爪曲线的跨机合同仍待验证。源状态输入和目标动作输出需分别验证，不能根据单点分布拟合完成双向映射。[Pro 来源与全量证据](SMOL-005-RECOVERY-001.md) · [固件与映射证据](CALIB-SEARCH-001.md)

### 完整离线回放审核

复用已有模型输出，未执行新推理。每种动作解释检查从静止起点到首点及剩余 49 段，最大关节采样步长 0.005 rad。V1 预测相关 2,421 个采样位姿，另有 J5 两条校准候选 10 个位姿。对七个具有碰撞网格的连杆执行环境碰撞和默认自碰撞检测，额外复查 SRDF 原标 Never 的非相邻对。角度越限的样本也计算几何，仅供诊断。检查基于离散点、官方网格及当前场景轮廓。[28 mm 桌板的完整报告](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/trajectory-audit.6d442094703c.json)

| 模型输入 / 输出假设 | 越限预测帧 | 越限插值样本 | 几何诊断 |
|---|---:|---:|---|
| 原始 wire / 恒等 | 6/50 | 62/538 | 未检出接触 |
| 原始 wire / 输出 J6 取 π−q | 50/50 | 222/523 | 未检出接触 |
| S SDK J6 / 恒等 | 0/50 | 0/420 | 七连杆场景与额外自碰撞复核均未检出接触 |
| S SDK J6 / 输出 J6 取 π−q | 50/50 | 639/940 | 额外检查检出 `link4 ↔ gripper_link`，80 个样本，涉及含起点过渡在内的前四段 |

第三行的 J4 起点到首目标相差 0.447 rad（25.6°）。若强行分配一个 20 Hz 源节拍，平均约 8.94 rad/s。块内最大相邻差分速率为 J4 约 2.15 rad/s、J6 约 2.78 rad/s。线性区间的位置连续，速度可在节点跳变。本轮保存每段差分以及逐轴位置、速率和二阶差分极值。官方 MoveIt 配置的六轴速度和加速度限制均为关闭状态，缺实机验证的限值、时间参数化和停止能力，动力学审核未通过部署门。真实环境障碍补入后仍需带裕量复核。

归档主机接收间隔 22.897 ms，小于 CAM-001 名义 20 Hz 发布的一帧 50 ms。采用一帧作为静止诊断配对的临时主机时间窗，结合递增帧和一致的静态姿态，该组通过初步观测配对。Windows 的时间戳在驱动返回图像后记录，WSL 关节时间戳在收到 WebSocket 消息时记录，实际曝光和舵机采样时刻仍未知。被动反馈约 1 Hz，闭环时效及运动校准的速度采样须独立验证。

### M3S-002.1 · 静态基线与首次低速校准

六轴原始读数和 S SDK 参考值已登记为 M3S-002.1-STATIC-001。J6 的闭合参考换算为 −4.1×10⁻¹⁰ rad，来自 wire 小数舍入。物理方向、零点及夹爪开口列留待现场校准。[六轴测量表](../../m3s/offline/m3s-002-measurements.csv) · [实机停止语义](../../m3s/records/SAFETY.md)

1. **现场障碍。** 保持机械臂静止。记录桌沿夹具有没有高出台面的部分及最大外凸尺寸，确认左右侧壁与桌边是否齐平。桌外前伸 D6 若进入活动范围，记录前伸区起止位置。相机画面可辅助识别物件。
2. **白框与线缆。** 对正式抓放场景，量两只白框临近边缘相对底座中心的前后、左右距离及最高框沿，记录开口方向。确认腕部与夹爪电缆是否有松弛环或可能挂到隔板、侧壁和夹具的位置。若首次校准采用清空台面，先在安全断电状态由现场操作者移走抓放物体，再为清场场景单独复核；恢复正式 V1 布置后仍按实测框位审核。
3. **校准准备。** 拟选 J5 滚转，减小其他连杆扫掠。离线筛查了从归档起点单独 ±1° 的路径，各 5 个样本，均在模型界限内且未检出碰撞。现场需确认腕线在候选方向有余量，准备从柜外可见的角度参考。验证能约束、观察低速的单关节执行和停止链路，现场人员在扫掠区外确认断电可达。现有约 1 Hz Wi-Fi 反馈可用于比较稳定前后的角度，单凭该反馈无法验收运动中的峰值速度。
4. **独立授权后再验证。** 暂拟空载、仅一个方向、单次 J5 ≤1°，计划速度 ≤1°/s，实际幅度和速度须由获验收的执行能力及停止余量确认。记录起始和结束六轴、物理滚转方向、静止反馈、告警及缆线状态。其余轴保持，异常立刻进入停止流程，回程按单独检查处理。首次校准使用独立路径，Action Adapter 保持锁定。

### M3S-002.1 · 首次试动停点

用户答复「有余量，直接操作吧」，登记为线缆有余量的现场反馈与本次 J5 校准授权。复核固定原厂 0.84 示例的 `uart_ctrl.h:5–21`、`http_server.h:36–56`、`RoArm-M3_module.h:376–384,770–798,895–898` 与 `RoArm-M3_advance.h:253–259`。单轴滚转直接将目标下发给舵机，速度和加速度参数传入舵机接口。软件停止置位并可清待发队列，已下发单轴目标的制动行为无源码证据。静态可见的 StopFlag 检查位于笛卡尔插值与任务播放。现行设备固件版本、J5 低速参数实际单位及最小可控速度未确认。此前的 host-close 验收支持主机断连锁存，硬件制动仍待验。[原厂示例包](https://files.waveshare.com/wiki/RoArm-M3/RoArm-M3_example_20260701.zip) · [既有安全验收](../../m3s/records/ACCEPTANCE.md)

暂停于 `M3S-002.1 / AUTHORIZATION_RECEIVED / BLOCKED_ON_VERIFIED_SINGLE_JOINT_SPEED_AND_STOP`。本次授权已收到。启动前仍须确定匹配现场固件的单轴低速执行路径、在途目标停止或可独立确认的受控停止路径，并复核当前线缆及夹具的活动净空。首次试动只验证 J5 的局部响应、方向和保持情况。正式红球抓放还须完成其余轴、零点、夹爪幅度和映射后全轨迹验收。本轮运动指令 0 条。

复验命令从项目根运行，读取 F 盘已有输出并调用离线碰撞检查器，报告按工作空间配置哈希保存。

```bash
python3 -B m3s/offline/audit_v1.py /mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3
```

## VLA-M3S-V1.2 · 固定三维候选工作区

WORKSPACE-001.5 改用候选 TCP 矩形体和全连杆高度上限。沿用 D1–D9、28 mm 桌板、Z=0 桌面和此前的固定底座对齐。MoveIt 原有七个碰撞网格、桌面、隔板、墙体与碰撞矩阵继续参与检查。以底座旋转中心的桌面投影为原点，X 向桌内、Y 向物理左侧。TCP 采用官方 `hand_tcp`，候选 X=100～450 mm、Y=±250 mm，补以 Z=0～450 mm。每个采样姿态另用全部连杆碰撞网格的实变换顶点计算最高 Z，超过 450 mm 直接拒绝。450 mm 与现场隔板下表面标称相差 140 mm。腕部线缆、实际夹具、白框与对象的包络未包含在官方机械臂网格内。[MoveIt 检查语义](https://moveit.picknik.ai/humble/doc/examples/planning_scene/planning_scene_tutorial.html)

### 当前图像和候选可达性

用实时 CAM-001 1080p 原图和正式 ROI 人工复核。红球在中央偏下，附近桌面目视可用。上方白框为已确认的左框，右下为右框，两个开口可见。图像内没有可确认的实验长方体，机械臂下方可见一部手机。当前图像足以确定 V1 的目标物和投放开口；V2 要求的四件物体当前未齐。ROI 像素定位用于布置核对，相机到基座的换算尚未验收，实际物体落在候选毫米边界内与否暂不能判定。[本轮原图](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/workspace-001.5-view.ybqvddwy/raw.jpg) · [画面判断](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/workspace-001.5-view.ybqvddwy/image-judgment.json)

以 J1 从 −0.65 到 0.65 rad 的 9 个均匀点，J2 取 [0.12,0.34,0.55,0.76,0.97,1.15]，J3 取 [1.35,1.58,1.80,2.02,2.24,2.46]，J4 取 [−0.45,0,0.45]，J5 取归档角、J6 闭合，筛查了 972 个静态组合。524 个通过候选边界、限位和当前简化场景碰撞，其中 177 个 TCP 的 Z 在 0～70 mm。该组静态模型点的 X 极值约 101～432 mm，Y 极值约 ±243 mm。极值来自稀疏样本，抓取方向、夹爪开合、篮框边界与路径连通性未覆盖。[静态可达样本](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/workspace-001.5-view.ybqvddwy/reachability-samples.json)

### 预测轨迹与首次试动

对两组已有 50×6 SmolVLA 预测和两种 J6 动作解释进行 2,421 点回放，复用七连杆碰撞、关节限位与离线安全门控。四种解释的样本均在候选 TCP 和高度限值内，最高点均为 378.7 mm。原始输入／恒等解释有 7 段触及越限样本，两个输出 J6 经 `π−q` 的解释各有 50 段越限，后者中的 SDK 输入解释还有 4 段在额外自碰撞检查被拒绝。四种解释各 50 段均在 20 Hz 名义节拍下超过原有 0.1 rad/s 离线筛查阈值。该阈值用于诊断，实机速度能力及驱动参数仍待确认。所有解释都被拒绝。两次预测的暂定模型 TCP 均停留在 Y<0，当前块无进入正 Y 左侧的证据。对照姿态证实侧向出界能独立拒绝，桌面和隔板仍能检出原有接触。[完整轨迹审核](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.vsn9fee3/trajectory-audit.47c0119a4bff.json)

M3S-002.1 的 J5 空载 ±1° 候选仍通过本模型下的边界、限位、碰撞与一秒名义速度筛查。用户确认先尝试动作，再尝试抓取。已收到本次试动意向，授权不能替代运动条件。交叉核对本地存档的 2025-12-06 与 2026-07-01 官方固件示例，两个版本同样直接向滚转舵机下发单轴目标，软件停标志未显示会制动在途目标，实机限速和停止路径仍待验。随后分别验收六轴方向／零点和夹爪开度、双向映射与实际轨迹。V1 由 SmolVLA 产生抓放动作，门控拒绝超限动作。V2 复用同一工作区和门控，另验收四物体分拣。相机目视和稀疏关节筛查仅用于工作区验证。运动指令 0 条，Action Adapter 锁定。

首动复核时收到一帧新只读状态，J2 较归档位姿变化一个编码器刻度，其余五轴读数相同，设备无告警。用新读数重新计算 J5 双方向 10 个离线采样，均通过现有候选工作区与简化场景检查。当前停点仍为实机速度与停止路径待验。[新姿态与采样结果](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/workspace-001.5-view.ybqvddwy/j5-pose-refresh.json)

## M3S-002.1 · 原厂 Web 单轴实机验证

采用用户授权的实机优先方案。使用官方 Web 的单轴绝对弧度控制，J5 单独试动，SmolVLA 模型与 Action Adapter 不参与。现场确认由操作者在扫掠区外持有可达的物理断电措施，保持空载、人员及杂物离开扫掠区。复用已确认的 J5 候选净空和工作空间、限位及碰撞结果。发送前比较新六轴、告警与审核起点。实际方向、运动幅度、到位误差、联动及反馈时效均通过试动证据评估。物理断电是本阶段的停止后备，软件在途制动不作为已验证功能。[Waveshare 原厂单轴接口](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/#cmd_single_joint_ctrl---单独关节控制弧度制)

**M3S-002.1-J5-001** 经既有本机地址上的原厂 Web 接口发送一次，HTTP 200，设备返回 `ok=1`。请求轴 J5，目标绝对角 +0.004601942 rad，从 −0.007669904 rad 起步。名义位移 +8 个编码器刻度（0.703°），`spd=10`（约 0.879°/s），`acc=1`。从首组反馈到延后复查，J5 最终稳定在 −0.004601942 rad，实测反馈变化 +2 刻度（0.176°），与目标尚差 6 刻度（0.527°）。其余五轴在所有采样帧中未变，无设备告警。用户报告幅度太小。判定为原厂控制通道和 J5 单轴响应已实证，位置跟踪残差待核，未验收峰值速度或在途制动。[试动结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-001/result-summary.json)

**M3S-002.1-J5-002** 用户要求幅度增大后，按原 1° 上限，从新反馈 −0.004601942 rad 选择 +11 刻度（0.967°），目标绝对角 +0.012271846 rad，速度和加速度参数沿用首轮。新增路径的 5 个离线姿态通过工作区、关节限位、全连杆碰撞与名义速度检查。现场确认沿用同一试动窗口。推进一次原厂命令，HTTP 200、`ok=1`。四帧反馈 J5 均为 +0.004601942 rad，本次实测变化 +6 刻度（0.527°），与目标相差 5 刻度（0.439°）。其余轴读数未变，无告警。已完成基础单轴实机响应，实际峰值速度、停止响应与精确定位仍待验。后续优先准备 J6 空载开合和夹指间距配对，独立于 SmolVLA 动作执行。[新增路径](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-002/preflight-path.json) · [第二次原厂试动结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-002/result-summary.json)

**M3S-002.1-J5-003** 按授权扩大至 113 刻度（9.932°），使用 `spd=10`、`acc=1`，单次 HTTP 200。实际移动 9.580°，稳定在约 9.844°，其余五轴未变、无告警。两帧间隔 1.038 s，变化 4.395°，主机估算平均速度约 4.23°/s，高于名义 0.879°/s。续转目标约 19.775°，36 个采样点通过现有 MoveIt 检查，现场延伸净空与实际限速待确认。用户要求停止检查并直接发送，第四条未下发。Action Adapter 保持锁定。[第三次试动](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-003/result-summary.json) · [速度估算](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-003/rate-observation.json) · [候选续转](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-003/next-positive-10deg-offline.json)

**M3S-002.1-J5-004** 用户随后明确确认新增转角内线缆有余量，并要求继续。两帧新状态与已审核续转起点一致，无告警。按原厂 Web 接口同一参数发一次正向命令，目标约 +19.775°。HTTP 200、`ok=1`，实测移动约 9.492°，末三帧稳定在 +19.336°，与目标相差 0.439°。其余五轴在采样中未变，无设备告警。最大采样区间平均速度约 4.24°/s，峰值速度未验证。未补发，模型执行仍锁定。[第四次试动](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-004/result-summary.json)

## M3S-002.1 · J6 原厂空载开夹

**M3S-002.1-J6-001** 用户选定 J6 空载开夹约 10°。J6 wire 角减小为张开。现有场景用 `π−g` 解释模型 J6，36 个采样点通过工作区、位置限位和原有碰撞检查。原厂接口只发送一次，J6 目标 wire 角 2.968252825 rad，`spd=10`、`acc=1`。HTTP 200，设备返回 `ok=1`。首轮反馈仍在变化，继续被动读取，最终稳定在 2.975922728 rad，实测开夹约 9.492°、残差约 0.439°、其余五轴不变、无告警。该次验证空载开夹方向与独立通道。现场图像仍显示红球在桌面，实际夹指间距、持物与升离台面尚未验收。SmolVLA Action Adapter 保持锁定。[稳定反馈](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J6-001/settled-summary.json) · [开夹后现场原图](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J6-001/opened-camera.jpg)

## J5 分段回正

2026-12-16 22:43 KST，用户明确授权原厂 J5 空载低速两次回正，每次不超过 10°。沿用 RESUME-001 路径。各段开始前检查现场及两帧反馈，原厂 GET /js 单次发送 T=101、joint=5、spd=10、acc=1，禁用重试，各读七帧。两次 HTTP 200、ok=1，末五帧稳定，其他五轴不变，无告警。指令与原始遥测在各目录 single-request.json、feedback.jsonl。

- [M3S-002.1-J5-005](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-005/result-summary.json) 从 +19.336° 指向 +9.404°，实到 +10.020°。最大采样区间均速 0.07994 rad/s。
- [M3S-002.1-J5-006](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-006/result-summary.json) 余角超过 10°，目标设为 +0.088°，实到 +0.527°。最大采样区间均速 0.07209 rad/s。未验证瞬时峰速。

分段回正完成，仍有零位残差。未追加动作。[结束画面](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J5-006/after-roi.jpg) 显示空夹，球仍在桌面。后续定位球心及核对球径，尚未授权抓取。SmolVLA Action Adapter 锁定。

## VLA-M3S-V1.3 · 开夹状态下的单帧离线诊断

2026-12-16，恢复原厂 J5 后使用新场景与 J6 实际开度。通过 m3s_v1_observe.py、m3s_v1_predict.py --left-basket upper 和 m3s/offline/audit_v1.py 沿用现有流程。审核入口改为支持 S 侧实测开度 π−g，检查六轴起点限位，闭合舍入与非有限值等六个边界用例通过。主机接收差 20.72 ms，未验证传感器同步。[新观测与审核](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.e3qd4_33) 共 1,721 点，四种解释均未通过。SDK 输入、动作按模型角解释时 49/50 段超 0.1 rad/s。采用 orientation_test.py 对同一静态图像做两个朝向、三组种子、左右指令对照，复用一个原结果。[十二组对照](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.e3qd4_33/probe-summary.json) 没有证据表明首块接近球心或能完成指定投放。未将对照结果下发。

M3S-002.1-BALL-001 使用归档原图、候选内参与官方 STL 做独立原厂基线准备。geometry.py 两种参考点假设估计球心约 (205,36,18) 和 (203,8,18) mm，横向分歧约 28 mm。gap.py 及 pick.py 仅探索静态间隙与姿态，不代表可执行路径，未验证实际持球。用户要求提前暂停，stability.py 已中止，未满半小时。[几何和采样记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-001)。两项均无抓取运动，Action Adapter 锁定。

## M3S-002.1-RESTORE-001 · 2026-12-16 22:56 KST

实验已按用户要求暂停。用户确认清场并授权断电前复原，参照 J5-001/before.json。MoveIt 两段 159 点，另按 J6 实到角复核 J5 五点，均通过当前简化场景。原厂 T=101、spd=10、acc=1，J6 和 J5 依次各一条，均 HTTP 200、ok=1。前四轴与实验前一致，末四帧稳定，无设备告警。J5 +0.176°，J6 距闭合 0.615°，两轴分别较实验前偏差约 0.615°，未补发。[反馈记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESTORE-001)。实机控制与被动采样会话均已结束，用户自行断电，断电状态未确认。保持暂停及 Action Adapter 锁定。未完成实机抓球。下次获得恢复指示后重新确认现场及状态，参考 VLA-M3S-V1.3 和 M3S-002.1-BALL-001，不能沿用旧运动授权。

