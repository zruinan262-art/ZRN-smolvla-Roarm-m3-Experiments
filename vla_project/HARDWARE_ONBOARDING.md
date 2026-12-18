# RoArm 到货接入手册

适用 VLA-15D Waveshare First。进入任何真实 I/O 前，现场先过本项目 [安全档案](SAFETY.md)。

1. 在项目目录运行 `python3 -B -m scripts.check_hardware --config config/dual_arm.json`。
   它只枚举 /dev 可能的设备路径和未校准字段。用 `scripts.check_env` 检查 ENV-002。
2. 先确认一台 follower、电源和物理急停可用，再核对串口的稳定标识、波特率及角色。
   记录 leader 与 follower 对应关系。CLI 继续默认 MOCK。
3. 在现场配置副本填写真实相机的 index、width、height、fps，按
   `camera_mapping` 从模型观测字段指向本地相机 ID。配置并核验六关节顺序、零位、
   正方向、单位、夹爪映射、角度限位、最大步进、速度、加速度和控制周期。
   当前项目仅接受经验证的绝对关节角 degree 契约，夹爪特殊变换或 SDK 量化规则
   若不能由当前校准表示，需先扩展适配并验证，保持动作锁定。
4. 授权现场接入后，用 `prepare_real` 构造未连接的机器人、相机和安全控制对象。
   先做设备只读连接、姿态和帧率核对。设备接入和控制周期调度由现场集成包负责。
   采样时使用校准动作适配器的 `state_to_model` 统一模型坐标。
5. 先走单臂人工遥操作数据，做 LeRobot v2.1 录制及读回。现场应用确认任务和采样
   时间与动作对齐，记录 SDK 实际角度及夹爪语义。正式采集适配器复用官方 API。
6. 模型在离线样本的输出、单位、来源和时效通过后，建立新会话，核对静止反馈，
   执行现场授权的显式 `UNLOCK REAL`。先验收低速单臂与急停，再考虑第二台。
   设备断开、超时或急停后重新检查和解锁。软件急停不能取消已发出的运动。
7. 双臂先断电核实区分两路串口，验收左右顺序与 12 维切片。两臂 SDK 下发是顺序
   调用，存在第一臂已接收、第二臂失败的情况。现场需确认同步策略、独立断电及工作空间。
8. 云端只在认证、加密、访问控制与失效策略验收后接入。先用离线回放测网络时延与
   服务超时，再接本地控制。参见 [开发索引](DEVELOPMENT.md)。

本轮已验证的是 MOCK、项目安全门控替身以及只读设备枚举。现场 SDK 打开设备、相机采样、
调度周期、硬件级急停和真实校准仍需验证。

## VLA-DEV-005 · 单臂到货验收表

范围为一台 RoArm-M3-S、一个固定相机、一个物体、固定抓取方向、固定托盘。设备尚在安排发货。本节是静态源码核对及现场计划。

| 向量序号 | SDK 语义 | ROS2 M3 joint 名 |
| --- | --- | --- |
| 0 | base | base_link_to_link1 |
| 1 | shoulder | link1_to_link2 |
| 2 | elbow | link2_to_link3 |
| 3 | wrist | link3_to_link4 |
| 4 | roll | link4_to_link5 |
| 5 | hand/gripper 待现场确认模式 | link5_to_gripper_link |

本地 ROS2 驱动 `handle_m3_joint_states` 按上述名字重排 radian，再调用 `joints_radian_ctrl`。ENV-002 的 RoArm SDK 0.1.0 M3 getter 使用 feedback[4:10]，`joints_angle_get` 乘 180/π。项目 SDK 路径读 `joints_angle_get`，动作调用 `joints_angle_ctrl(angles, speed, acc)`。模型状态和动作各 6 维，状态是实测姿态，动作是与图像对时的遥操作绝对目标。仍需逐轴核对 M3-S 固件、零位、正方向、夹爪模式及实际量程。SDK speed/acc 参数范围不能当作现场安全速度。SDK 构造器会立即打开串口，feedback 请求也会写查询帧。两者均须在用户授权后执行。ROS2 和 VLA 控制禁止同时占用串口。

1. [ ] 清点机械臂、电源、USB 线和夹爪，机械固定底座并清空工作区。确认可触及的物理断电。用 `scripts.check_hardware --config config/single_arm.json` 只枚举设备。记录设备稳定 ID、固件和 SDK。
2. [ ] 授权后只读打开单一串口，静止姿态重复采样并记录 6 通道和超时。先确认失败能释放端口，再进行小幅单轴验证。每轴记录符号、零位、软限位、步幅、速度、加速度，夹爪单独验证。
3. [ ] 相机优先刚性顶装或斜俯视，覆盖物体、完整路径和托盘。固定曝光、白平衡、分辨率和帧率，保存标定板规格及多姿态 RGB 标定图。求内参与畸变，记录重投影误差。用桌面基准点估计相机到基座变换或桌面单应性，留独立实测点复核。检查夹爪遮挡、外参漂移、图像时间戳和相机断开后停机行为。
4. [ ] 人工遥操作每段从固定安全起点开始。经过定向接近、夹取、抬起、移到托盘、放置。先做一段采集试验，再按成功率和时序稳定性扩充。记录相机 ID、型号、分辨率、实际 FPS、采样和指令时序、任务文本、关节顺序、单位、校准版本。标记失败片段并单独保留。
5. [ ] 真数据使用单独 LeRobot v2.1 根目录，含 meta/info.json、episodes.jsonl、tasks.jsonl、episodes_stats.jsonl、data/chunk-* 和 videos/chunk-*。观测为 6D 状态及一路 RGB，目标为 6D absolute_joint degree。按固定 FPS 写媒体时间，在独立诊断记录中关联 episode/frame 和采样时钟。读回核对同步后，按 episode 划分训练/验证，统计仅来自训练划分。
6. [ ] 低速动作前核对物理断电和软件急停。限位、最大步幅、速度、加速度先人工标定。模拟测试旧帧、超时、相机丢帧、拔线和急停。现场验证触发后阻断新指令并锁存，恢复须人工确认及新会话。物理断电用于中断已经下发的动作。
7. [ ] 离线模型和本地控制接口分别通过后，用户单独授权低速固定方向 Demo。验收项包括单物体入托盘、无超限、断线无后续指令以及中止路径实测。双臂和多物体留在后续。

源码核对范围为 `src/roarm_main/roarm_driver/roarm_driver/roarm_driver.py`、SDK 的 `roarm.py`、
`generate.py`，以及项目 `app/hardware.py`、`config/single_arm.json`。本轮没有打开设备或运动。

## VLA-DEV-005 · 到货顺序与责任

| 顺序 | 到货检查 | 执行和授权 |
| --- | --- | --- |
| 1–3 | 开箱清点，固定底座，接正确电源及 USB | USER 现场，先确认物理断电可达 |
| 4–7 | Windows USB 识别，WSL 设备附加，记录两台稳定串口标识，识别相机，确认 leader/follower | USER 完成物理接线和 Windows 操作。Codex 仅在许可后观察目标设备。只让一台进入首轮 |
| 8–10 | SDK 只读通信、六关节顺序、零点/符号/角度标定 | AUTH 开串口及任何试动。Codex 根据实测写配置 |
| 11–13 | 软限位、夹爪开口和力度、单臂低速小幅试动 | USER 现场监护及急停，AUTH 每类首次动作 |
| 14–16 | 人工遥操作，首个真实 episode，检查时序、图像、统计和读回 | USER 操作，Codex 做获准记录及离线数据质量分析 |
| 17–18 | 真实轨迹回放，最后接 VLA | AUTH；先核对速度、边界、有效期和断线停止 |

采购已完成，当前不核对物品清单、尺寸或数量。夹爪、工作空间及相机同步尚未实测。

首次仅在到货并获授权后，由用户在 Windows 用 `usbipd list` 确认本次插入的 BUSID；未共享时由管理员执行 `usbipd bind --busid BUSID`，再以普通 PowerShell 执行 `usbipd attach --wsl --busid BUSID`。在 Ubuntu 先用 `lsusb`、`ls -l /dev/serial/by-id` 和 `ls -l /dev/video*` 枚举。两台逐台插拔核对稳定标识，不按 ttyUSB0/1 猜角色。相机能否在 WSL 产生可用视频设备需现场检查。结束后由用户在 Windows `usbipd detach --busid BUSID`。以上为方案，本轮未运行设备操作。[Microsoft WSL USB 文档](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)

## VLA-DEV-007.3–007.4 · 角色与首轮遥操作

到货前只运行 check_hardware --config config/device_calibration.json，读取稳定名、ttyUSB/ttyACM、video 和权限，不打开设备。离线 check_camera_file 输入合成视频，报告分辨率、BGR 转 RGB、声明帧与解码帧差、视频 FPS、解码单调时标，可输出一个 PNG。解码时标与实际相机曝光时钟分开。到货后按前文 usbipd 流程记录设备序列、物理标签、USB 路径、角色与 Camera A/B feature。先明确领导器、跟随器，再按一台单关节低速、多关节低速、独立两台通信验证、遥操作顺序推进。每类首次真实 I/O 需授权，由用户做好固定、供电、清空工作区与物理断电准备。

官方 roarm_m3.py 使用 leader 的 joints_angle_get 作为目标，follower 通过 joints_angle_ctrl，下发后可另读反馈。连接与动作均受授权。当前 mock leader 读命名的状态，再排序、做 radian/degree 转换并复用控制器检查。真实自由拖动、卸力、设备间零位、夹爪映射以及实际 FPS 均待现场验收。

## VLA-DEV-008.5 · 到货后单臂最短路径

从项目目录执行，`PY=~/vla_envs/waveshare/bin/python`。MAN-007 为到货后的现场工作，须等设备到货并在场确认安全条件。到货首个执行点是 005 的开箱与固定。串口只读查询、试动及遥操作依照原 AUTH 分别批准。

| 顺序 | MANUAL 与 AUTH | 命令或入口及验收 |
| --- | --- | --- |
| 1 开箱 | 用户现场，电源断开 | 不需软件命令。核对 M3-S、铭牌、运输损伤、电源及线缆，记录实际设备 |
| 2 固定 | 用户固定 follower 与相机 | 不需软件命令。底座和相机不松动，夹持区与工作区清空 |
| 3 电源和停止 | 用户按铭牌核对供电，保持物理断电可达 | 不需软件命令。能在工作区外切断供电，现场监护就位 |
| 4 USB 识别 | 用户接 USB 并操作 Windows。WSL 附加与目标枚举获准后执行 | 复用前文 `usbipd list/bind/attach`、`lsusb` 和 `ls -l /dev/serial/by-id`，再用 `"$PY" -B -m scripts.check_hardware --config config/single_arm.json`。记录稳定 ID 和相机路径，枚举结果清楚，无串口打开 |
| 5 角色绑定 | 用户逐台核对标签。首轮单 follower，若使用独立 leader，先确认角色和映射 | 复跑同一 `check_hardware`，审阅 `device_calibration.json` 和现场版 single_arm 配置，稳定 ID 不重复，ROS2 驱动已退出，配置仍锁定 |
| 6 标定 | AUTH 打开目标串口与反馈查询，标定涉及动作时另获准 | 使用现场审阅的 SDK 会话，先静止读取 `joints_angle_get()`，标定相机几何及时戳。记录六维角度、零位、正方向、夹爪模式、标定 ID；先确认异常时端口能释放 |
| 7 单臂试动 | AUTH 现场低速单轴，用户控制物理断电 | 仅在现场审阅入口通过本地控制器提交单轴动作。逐轴记录反馈方向、最大步幅、软件锁存和物理断电。任一错向或失联停机 |
| 8 遥操作 | AUTH 用户现场低速操作，明确输入设备与单 follower 的对应 | 接入确认过的 leader/人工输入与本地控制器。核对反馈与目标、夹爪、限位及中止。固定 Waveshare roarm_m3 的直发路径用 speed=0/acc=0，项目需现场审阅控制入口后才使用 |
| 9 首个真实 episode | AUTH 获准后记录，用户给出成功/失败标签 | 用审阅后的采集入口调用项目 `EpisodeCapture` 写独立 v2.1 数据根，核对真实 RGB、六维 state/action、任务、时序 sidecar、完成标志和版本。实际运行入口须在 005 现场确认 |
| 10 质量检查 | AUTO 已授权本地只读分析 | `bash scripts/with_ffmpeg.sh auto "$PY" -B -m scripts.check_data_quality "$DATA" --repo-id "$REPO_ID" --width 6 --calibration "$CAL"`。核对帧数、媒体读回、六维、时钟、完成标志和软限位。首个 episode 用于数据链验收，采集更多合格 episode 后才能分训练/验证 |

第 6–9 步的串口、设备角色、速度、限位和正式现场入口须从 005 的实测与授权得到。现有 app 命令入口仅支持 MOCK，不能用它完成现场试动或采集。官方 CLI 会打开并驱动已配置设备，现阶段保留人工和授权门控。本轮各现场项目为未验证。

## VLA-DEV-011.9 · 路线 C 待现场验证

现场保持 motion=locked 和未验证字段为空。由用户固定底座、保证物理断电可达，逐台核对两台 RoArm 的稳定 USB/串口 ID、固件与 Leader/Follower 角色，逐台核对相机 ID、视角与模型特征。两臂同时作为执行器的十二维场景另作验收。先只枚举路径和权限，连接及真实动作另获授权。

先测每轴零点、正方向、限角、步幅、速度和夹爪含义，再以现有 OpenCVCamera 与 capture 录真实 RGB、关节反馈、采样时钟和示教目标。单独 real_teleop 根目录保存 LeRobot v2.1、质量报告、标定版本和审定 episode 清单。按 episode 分离训练与验证，训练统计只看训练划分，再运行 expert-only 前置检查。所有现场值保持 UNVERIFIED。
