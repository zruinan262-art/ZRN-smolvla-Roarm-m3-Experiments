# 实验记录

## M3S-001-PREP-001 · 2026-12-09

目的为准备 M3-S 本机硬件验收、标定和首段示教采集。与现有 SmolVLA、π0 和 Demo 工程独立。

| 编号 | 检查与结果 |
|---|---|
| M3S-001.1.1 | 读取 HARDWARE_ONBOARDING、SAFETY、ENVIRONMENT、RUNTIME_SETUP、CALIB-SEARCH-001，定位 VLA-DEV-005、MAN-007 与 DEMO2-001。复用已有单臂开放顺序和设备清单 |
| M3S-001.1.2 | `uname -r` 与 `/etc/os-release` 确认 WSL 内核和发行版。`dpkg-query -W` 查看 ROS2、MoveIt2 和 serial 系统包；两套解释器加 `-B` 读取 pyserial 版本和 ENV-002 包元数据。`git rev-parse HEAD` 核对 Waveshare LeRobot 固定提交。运行项目只读设备枚举并用 `ps -eo pid,ppid,stat,args` 在宿主 WSL 视图筛查相关进程。[结果](HARDWARE.md) |
| M3S-001.1.3 | 读取本地 roarm_driver 和 SDK，核对历史官方固件引用。公开固件压缩包在内存中校验 SHA256 后读取源文件，确定串口、启动 OLED、自动 INIT、boot mission 和反馈处理。[接口](KNOWLEDGE.md) |
| M3S-001.1.4 | 拟定用户现场流程，固定和物理断电先于上电与串口，静止反馈与运动标定分开。[验收](ACCEPTANCE.md) |
| M3S-001.1.5 | 建立独立实验索引与六类记录，登记 ARM-DOC-001 候选来源。[问题](ERRORS.md) |

本轮没有上电、开实际串口、发送任何硬件指令、执行运动、安装软件、训练或租用 GPU。未改官方驱动、Demo V1、既有环境和历史档案，未执行 Git 写操作。设备身份、固件版本、物理急停及连续反馈的现场验收均未执行。暂停于 **M3S-001.2**。

## M3S-CAM-SW-001 · 2026-12-10

联合软件准备沿用原 M3S-SW-001 和 CAM-001 编号。CAM-001 的 Windows/WSL2 软件工具独立保存于 `../camera/`。软件测试使用合成帧、视频和标定参数。实际摄像头与机械臂验收仍等待现场授权。[联合档案](M3S-CAM-SW-001.md)

## M3S-001.2 · 2026-12-16

目的为核对到货后双系统网络并读取原厂实机遥测。沿用既有编号、原厂离线资料和 ENV-002 现有依赖。

| 执行入口 | 用途与结果 |
|---|---|
| Windows PowerShell `ping 192.0.2.113` | 用户提供四包统计。Windows 原生 GET 另外通过，见下方命令 |
| WSL2 `ping -n -c 4 -W 2 192.0.2.113` | 禁用反查，发送四包，单包等待上限 2 秒。四包均返回 |
| WSL2 `curl --noproxy '*' -sS --max-time 18 --output /dev/null --write-out 'HTTP %{http_code} peer=%{remote_ip} bytes=%{size_download}\n' http://192.0.2.113/` | 直连，只打印状态码、对端与大小。HTTP 200，完整 58,639 字节 |
| Windows PowerShell `curl.exe --noproxy "*" -fsS --max-time 15 -o NUL -w "HTTP %{http_code}\n" http://192.0.2.113/` | 用户原生执行，直连 GET 并丢弃响应体。回报 `HTTP 200` |
| 工作区根目录 `~/vla_envs/waveshare/bin/python -B -m vla_project.m3s.readonly_state 192.0.2.113 --samples 3 --timeout 12` | 使用既有 ENV-002，接收三帧，12 秒总超时，关闭 WebSocket 后输出结构化 JSON。实机通过 |
| Python 离线断言 | 验证六轴字段顺序、STA 断开表示、拒绝布尔角度/非有限坐标/非法电压告警以及总超时 |

本轮设备访问使用 ICMP、根页面 GET 和被动 WebSocket，JSON 指令发送次数为 0。WSL 首次 HTTP GET 响应体超时，单次复验完整。WSL 调用 Windows 可执行程序失败，Windows HTTP 由用户原生终端补证。实际读数及未完成现场项目见 [验收记录](ACCEPTANCE.md)，状态停在 `M3S-001.2 / READONLY_NETWORK_VERIFIED / PENDING_ONSITE_EVIDENCE`。

## WSL-INTEROP-FIX-001 · 2026-12-16

目的为复验重启后的 Codex WSL 互操作，并继续 M3S-001.2 被动通信验收。

- 用户独立终端报告 CMD、PowerShell 和 Windows PATH 正常，使用 `/run/WSL/1527_interop`。Codex 实际继承 `WSL_INTEROP=/run/WSL/331_interop`。默认沙箱内 `stat -c '%F %a' "$WSL_INTEROP"` 未看到该 Socket，两种 Windows 程序都报 `UtilBindVsockAnyPort:317: socket failed 1`。
- 经单次只读审批，`ls -ld /run/WSL /run/WSL/*_interop` 看到了 331 和 1527 两个 Socket。同一 331 环境下，`cmd.exe /d /c 'echo CMD_OK'` 与 `powershell.exe -NoProfile -NonInteractive -Command 'Write-Output PS_OK'` 均成功。参数分别禁用 CMD AutoRun、禁用 PowerShell Profile 和交互，执行的命令仅打印标记。CMD 同时报告 UNC 当前目录回退。宿主互操作已验证，默认沙箱内调用仍受限。
- 复用 `~/vla_envs/waveshare/bin/python -B -m vla_project.m3s.readonly_state 192.0.2.113 --samples 3 --timeout 12`。该命令使用既有环境，禁止生成字节码，以模块方式被动接收 3 帧，整体超时 12 秒。三帧六轴读数一致，末端 XYZ 约 `[357.127, -12.605, 184.612]` mm，过流、过温标记均为 false，电压告警字段为 0。帧间约 0.985 s 和 0.992 s。应用层发送的机械臂 JSON 指令为 0。该复验不依赖 Windows 互操作。

归档涉及本实验记录与 [M3S-001.2 验收](ACCEPTANCE.md)。现场验收暂停点仍为 `M3S-001.2 / READONLY_NETWORK_VERIFIED / PENDING_ONSITE_EVIDENCE`。

## WORKSPACE-001.4.1 · 2026-12-16

目的为验收当前安装下 CAM-001 的实时链路与可视范围。通过 `bash vla_project/m3s/camera/fast_track_003/live.sh` 启动原 Windows DirectShow 发布器及 WSL GUI。首启 10 秒内未收到首帧，但 Windows 已确认 CAM-001 并完成模式协商。将该脚本首帧等待上限调至 30 秒后，复试成功。X11 确认 Original、Vision、HSV 三个窗口打开。

- CAM-001 以唯一匹配的 USB VID:PID `05a3:9230` 连接。协商 1280×720 MJPG，传输目标 20 Hz，使用已有 CAM-001.7 针孔校正。
- WSL 短测收到 84 个不同帧，用首末采集时间差 4.704 s 计算约 17.64 FPS，样本序号内有 11 个未观察到的帧。发布器在 73.51 s 内尝试发布 1470 帧，成功 1271 帧（约 17.29 Hz），写入失败 199 次，读帧错误 0。
- 84 帧中累计 33 个蓝色候选，尚未核实对应方块还是球。留证帧无候选，后续约 2 秒取证窗口也未捕获候选。原始图像确认桌面中央部分可见，其中仅能确认一个画面边缘被截断的白框，另一个白框、两框完整框口和计划抓取区边界待现场确认。
- F 盘 `Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/live.mqFAoB/WORKSPACE-001.4.1` 保存原始 JPEG、标定元数据、检测渲染图 `detections.png` 和 `verification.json`。原始 JPEG 包通过完整性校验。WSLg 窗口截图读取失败，检测渲染图由同一原帧和现有检测绘制函数生成。协商与停止统计见上一级 `preview.start.json`、`preview.result.json`。
- 联合状态为链路已验证、物体检测和完整覆盖未验证，详见 [验收](ACCEPTANCE.md#workspace-00141--现场视觉验收)。机械臂运动命令发送数量为 0。

用户随后报告画面似乎卡住。原短测发布器已停止，旧窗口仍可见。重新打开 `live.UOPbss`，核对新发布帧序号 8 → 27 → 46 持续增长，采集时间戳同步递增。新窗口保留供集中现场确认。

## WORKSPACE-001.4.2 · 2026-12-16

使用既有 DirectShow PowerShell `-Controls` 只读查询，扩展同一入口读取增益，实际数值见 F 盘 `controls.json`。使用同一传输包和 CAM-001.7 两套参数生成原图、两套校正图、对比图和原画幅覆盖边界。已有内参和原始采集保存行为继续沿用。用 `live.sh --keep-open --mode raw` 开启调位窗口，`--keep-open` 使预览持续至退出，`--mode raw` 从原始模式启动。新窗口收到递增帧序号 121、131、140。共发送 0 条机械臂运动指令。

暂停于 `WORKSPACE-001.4.2 / DIAGNOSED / WAITING_FOR_LIGHTING_AND_CAMERA_ADJUSTMENT`。[项目问题](ERRORS.md#workspace-00142--2026-12-16) · [F 盘报告](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/live.UOPbss/WORKSPACE-001.4.2/REPORT.md)

## WORKSPACE-001.4.3 · 2026-12-16

使用既有 DirectShow 发布器的 `fov` 短测分支，对 4:3、5:4 和 16:9 的实际协商尺寸留证。Windows 侧以 `run.ps1 -Controls -MinZoom -Encoding fov` 查询变焦和平移；设备未提供可用读值，本轮未写入控件。用同机位固定特征比较实际构图，1080p 原图在测试模式中覆盖最宽。另以现有 720p 鱼眼参数验证带黑边的完整画幅预览投影，独立保存。启用 `live.sh --keep-open --capture-size 1920x1080 --mode raw` 并收到无序号缺口的连续 48 帧，约 19.86 FPS。机械臂运动指令 0 条。

暂停于 `WORKSPACE-001.4.3 / MAX_FOV_PREVIEW_ACTIVE / PENDING_ONSITE_CONFIRMATION`。[F 盘报告](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-001.4.3/REPORT.md)

最初的预览会话收到终止信号后，改用独立会话启动同一模式。现行预览为 `live.dNVbOP`，复验样本序号 269 → 288，分辨率 1920×1080，三个窗口已打开。

## WORKSPACE-001.4.4 · 2026-12-16

固定 ROI 接入 FAST-TRACK-003，可鼠标选区、切换显示、保存、加载和重置。使用 `verify_roi.py ARCHIVED_PACKET OUTPUT_DIR` 对 F 盘实拍传输包测试，输入为归档 JPEG 包，输出为新的验收目录。1080p 回放确认 HSV 输入在全幅与 1550×810 ROI 间正确切换，原始照片和录制包逐字节一致，坐标及内参变换通过。必要的旧版 720p 录制完整性复查也通过。实际 CAM-001 窗口与连续新帧已验证，示例配置未作为现场选区应用。

暂停于 `WORKSPACE-001.4.4 / ROI_PREVIEW_ACTIVE / WAITING_FOR_FINAL_ROI_SELECTION`。[F 盘报告](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-001.4.4/REPORT.md)

用户完成现场选区后复验。F 盘原配置已存在，直接调用实际界面的配置加载与重载方法，确认 RAW 1920×1080、XYWH [800, 4, 1088, 1055]、裁剪 1088×1055。应用于当前帧成功，配置文件哈希保持一致，实时序号从 11764 增至 11778。状态为 `WORKSPACE-001.4.4 / ROI_SAVED_AND_RELOAD_VERIFIED`。机械臂运动命令 0 条。[正式选区复验](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-001.4.4/selected-roi-verification.json)

## M3S-OFFLINE-PREP-001 · 2026-12-16

目的为利用补光等待期完成 1080p 与 ROI 标定接入准备、桌柜模型与运动门控模板、M3S-002 及 ROS2／LeRobot 复用核查。命令入口、各模块与现场依赖见 [离线说明](../offline/README.md)。

- CAM-001.7 使用 WORKSPACE-001.4.3 原始画幅证据，排除将 720p 参数按分辨率比例套给 1080p。为 1080p 增加独立采集与拟合路径。23 张合成训练帧、6 张独立合成验证帧覆盖 9/9 网格，针孔和鱼眼重投影 RMS 为 0.0431 和 0.0433 px。合成文件按独立目录保存。
- CAM-001.8 复用测得的全幅 K/D。已裁剪原图使用正式 ROI 加回源像素偏移。合成同图全幅和裁剪检测角点最大差 0.044 px，留出点平面定位 RMS 约 0.021～0.022 mm。720p 已有实拍图入口回归通过，1080p 缺少内参和传入 720p YAML 均明确拒绝。真实 1080p 与基座外参仍待现场。[相机复验](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7/1080p/synthetic-offline.gw7km0zw/verification.json)
- MoveIt 场景装入 7 个具有碰撞几何的机器人 link 和 5 个桌柜障碍。默认模型角度的接触对象包括底座与桌面、link5 与隔板、夹爪与隔板。加入显式测试障碍后确认 link2 接触。采样轨迹拒绝碰撞段和关节越界段。简化模型未批准用于实机运动。[场景输出](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-OFFLINE-PREP-001/scene.txt)
- 模拟验证八类门控情形。关节越界、速度超限、碰撞未验、断连、状态超时、时间戳异常、设备告警和操作员停止均拒绝。停止锁存后重新收到新状态仍拒绝。现场传输、固件停止和制动效果待验。M3S-002 六轴及夹爪采样表只登记已有接口字段，现场测量字段待填。
- 全部测试使用本地模型、合成数据或既有归档，机械臂运动命令发送数为 0。

暂停于 `M3S-OFFLINE-PREP-001 / OFFLINE_VERIFIED / WAITING_FOR_LIGHTING_AND_ONSITE_SAFETY_EVIDENCE`。现场依赖为补光并固定机位、实拍 1080p 棋盘、完成实机硬件及物理停止验收、复核安装几何，之后按原顺序进入 M3S-002。

## CAM-001.7-1080P-001 · 2026-12-16

启动现有 1080p 采集脚本，使用室内光照，WORKSPACE-ERR-001 延后处理。20 张训练图和 11 张独立验证图全部通过筛查；两模型均拟合，实际验收停在候选状态。一次鱼眼高阶项限制诊断确认原投影无有效映射，修正形状后验证误差仍约 2.48 px。恢复原始 1080p 和正式 ROI 预览。Windows PnP 与 WSL 节点只读补查未确认串口，物理现场项目仍待证。机械臂运动指令 0 条。[相机复核](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7/1080p/capture.AoD5jS/results/ONSITE-REVIEW.md) · [并行 SmolVLA 核查](../../smolvla/records/SMOL-M3S-PREP-001.md)

## M3S-002.1-RESUME-002 · 2026-12-17 KST

从 [V1.4](../../smolvla/records/VLA-M3S-V1.4.md) 继续原厂红球实验。现场报告已开 LED，灯带本体不影响净空。首次连接旧地址报 No route to host，Windows 互操作报 UtilBindVsockAnyPort。用户侧启动 `bash ~/roarm_ws/vla_project/m3s/camera/fast_track_003/live.sh --keep-open --capture-size 1920x1080 --mode raw`。CAM-001 会话 live.LeY6Mk 采用 DirectShow MJPG，原图 1920×1080，正式 ROI 为 [800,4,1088,1055]。启动调位时画面偏离工作台，已舍弃该帧。[协商记录](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/live.LeY6Mk/preview.start.json)

11:33:47 通过 Waveshare 环境调用 `m3s.readonly_state.read_snapshot("192.0.2.113", samples=3, timeout=10)`。三帧六轴相同，过流、过温、电压告警均未触发。反馈间隔 1.052 s、1.034 s。相对 RESTORE-001，J2 增加 1.758°。本次以新反馈建立独立起点，未发运动命令。[被动反馈](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-113347-411603.json)

临时构建目录已清空，使用 ROS 2 Humble 和 `cmake -S m3s/offline -B /tmp/m3s-offline-scene-build`、`cmake --build /tmp/m3s-offline-scene-build -j2` 恢复现有检查器。复用 BALL-002 的 `path_trial.screen`，按 J1、J4、J2、J3 各从新起点模拟正负 11 刻度（约 0.967°）分别回原位，每轴 17 个采样均通过原双框简化场景、限位、自碰撞、空间和名义速度筛查，最高网格 375.47 mm。原框位为估算，当前机位和现场净空需独立确认。上述结果仅用于离线审核，实际方向、回差、速度和在途停止待验。[分轴审核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-113347-411603-J1-J4.json)

## WORKSPACE-001.4.5 · 2026-12-17 KST

用户要求重选 Vision 有效画面。用 `RawROI` 和 `save_roi` 保存 [Vision 选区](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-001.4.5/roi.json)，原图 XYWH [416,4,1088,1055]。通过现有 C 裁剪及 L 重载功能更新 live.LeY6Mk，窗口复核显示 ROI loaded，底座、夹指、双框和中央区域完整。载入后恢复原正式文件，其 SHA-256 与 WORKSPACE-001.4.4 一致。当前窗口用新框，重启或按 L 会重新加载 V1.4 正式框 [800,4,1088,1055]。摄像头位置已变，早先像素坐标和位姿估计仅作历史参考。

11:41:47 使用 `read_packet` 核对同一流的 10361 → 10369 号采样。保存第 10369 帧原始传输 JPEG 并核对 SHA-256。LED 下红球在桌面，两框为空，红球像素区域在新选区中心约 (560,705)，原图约 (976,709)。单帧颜色统计仅用于观察。WORKSPACE-ERR-001 已关闭。[实拍](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-ERR-001/raw.jpg) · [统计](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-ERR-001/measurement.json)

## M3S-002.1 · J1、J4、J2、J3 空载分轴标定 · 2026-12-17 KST

用户确认已离开、能断电，要求底座约 10°，其余试动加大幅度。按 4096 格/转选择 J1 正向 113 格，其余正向 56 格。每次在 ENV-002 读取三帧同机反馈，以实到角调用 BALL-002 的 `path_trial.screen` 复核，检查画面和告警后通过原厂 HTTP GET `/js` 单发一次绝对弧度指令，`T=101, spd=10, acc=1`。发送前独占写请求记录，禁止重试，反馈、接收时间和回执分存。相机和设备 XYZ 用于核对方向，XYZ 由设备根据关节计算。J2 以单个逻辑肩轴控制，反馈为主舵机。SmolVLA Action Adapter 锁定。

| 记录 | 正向目标增量 | 正向实测 | 回程实测 | 回程后相对起点 | 检查结果 |
|---|---:|---:|---:|---:|---|
| [J1-001](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J1-001) | 9.932° | 7.646° | −5.186° | +2.461° | 正向向左，腕部与指尖图像移动，回程反向。稍后静止读数又减少 1 格 |
| [J4-001](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J4-001) | 4.922° | 4.658° | −3.604° | +1.055° | 正向腕俯仰向下，设备 Z 减少 13.72 mm，回程上抬 |
| [J2-001](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J2-001) | 4.922° | 5.449° | −2.549° | +2.900° | 正向前倾，设备 Z 减少 34.28 mm，超目标 6 格后停发。用户确认并授权单次回程，待手臂离场后执行，复查三帧稳定 |
| [J3-001](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J3-001) | 4.922° | 5.186° | −2.197° | +2.988° | 正向向下，设备 Z 减少 27.87 mm，超目标 3 格后停发，用户确认并授权一次回程，复查三帧稳定 |

J2 和 J3 正向均超过目标加 1 格的在线监测界限，结束相应会话，保留 `out-result.json` 的拒绝结果。J3 的 90 格扩展区间只作离线净空检查。重新核对实际路径和现场后才允许回程。超程后状态分别见 [J2](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-114745-148523.json)、[J3](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-115008-059287.json)。这两次实际验证了主机阻止下一条命令，未验收在途制动。关节精确定位、夹指实测净间隙和空载悬停仍待验证。

J3 回程第一次预检发现约 9.98% 选区像素变化，发送前终止。画面恢复稳定后重新审核，执行一次。四轴累计 8 条，逐段复核共 180 个样本。8 条均 HTTP 200、ok=1，非目标轴在对应反馈窗口内稳定，过流、过温和电压告警均未触发。最高采样区间平均速度约 4.33°/s，约 1 Hz 反馈无法验证峰速。11:52:48 稳定后结束控制、被动采样会话。本次授权已用完。测量表中 SDK 和模型列沿用原厂前四轴映射，独立实物角度栏留空。[八段汇总](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/joint-summary.json) · [最终反馈](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-115248-694789.json) · [测量表](../offline/m3s-002-measurements.csv)

### M3S-002.1-BALL-002 · 本机实测偏差复核

从旧 `candidate.npz` 提取最后 30 mm 下降段 40 点及夹持姿态。取本轮每轴正、反向各一次“实到减目标”的误差，组合 16 种偏移，用原有 FK、夹指三角面及 MoveIt 检查。14 种在下降段模型中提前碰球，4 种在下降终点或夹持姿态检出桌面碰撞，网格最低 −1.27 mm，接触位置最大偏移 27.95 mm。单次观测组合只作风险诊断，不能推断发生概率或误差上界。原路径维持禁止直接下发。待实测红球、夹指和框口，空载悬停验证前只做几何审核。[16 组结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/ball002-signed-error-check.json)

## M3S-002.1-BALL-003 · 现场尺寸修正 · 2026-12-17 KST

用户报红球直径“3.7”，暂按厘米换算为 37 mm。用 BALL-002 目录下的 `python3 -B` 离线调用 `validate.contact(18.5,113.)` 和 `pair`。理想接触开度角由 30.393° 改为 31.337°，以原开夹反馈 43.857° 和原侧移 6 mm 计算的两侧名义余量为 6.00、7.37 mm。沿用旧姿态对直径 37 mm 桌面球会有约 0.50、0.76 mm 模型重叠。角度是模型量，夹指实际间隙未验收。[球径试算](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/diameter-provisional.json)

CAM-001 新选区下，第 30199 帧红色区域中心约 (583,660) px，补光留证帧为 (560,705) px。球已移位，须以最终摆放处的现场尺寸为准。球心到桌前沿和左边缘的垂距分别为 F、L。若量到近侧球面，分别加半径换算到球心。沿用 D1、D2，得到 X=F−45、Y=380−L，球直接置于桌面时 Z=半径，单位均为 mm。未连接控制会话，实机指令 0 条，Action Adapter 锁定。

用户更正为从前沿、左沿分别量到球外皮约 340、340 mm，确认球直接置于桌面。早先报的左距 370 mm 作废。第 34016 帧红色区域边界 [555,632,57,57]。球心估计 **(313.5, 21.5, 18.5) mm**，相对旧假设变化 (+109.5, −0.5, +0.5) mm。小数来自尺寸换算，现场测量为约数。复用 11:52:48 关节反馈作为离线参考。断电前和重新上电后的起点不得混用。

在 [BALL-003](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003) 运行 `python3 -B review.py` 与 `python3 -B signed_check.py`，均只读 BALL-002，使用新目录独占保存结果。原竖直高位在球上方 100、130 mm 均达到 J4 上限且无精确解。保留原 118 段和最后 60 mm 垂直接近，将两个高位俯仰改为 82°、76°，转移段连续接入原 50° 释放角。1,440 点，最大 J4 79.57°。套用旧白筐实心包络，左筐与两指模型相交，球到旧包络的最小余量 −9.59 mm。**第一版审核失败**。旧筐位置和投影仅供排查，不代表实物已发生碰撞。[现场球位候选](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/field-340/candidate.json)

实测方向偏差 16 组用于新球位。16 组提前碰球，8 组触桌，最低模型高度 −9.46 mm，接触中心最大偏移 31.91 mm。空载悬停点 16 组均未发现越界或碰撞，最小指球间隙 53.01 mm。只验证该点，未验证到达顺序、动态和实机。禁止按整段下发。[偏差和悬停诊断](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/field-340/signed-error-check.json)

12:04 KST 用户确认已断电停稳，画面可见夹爪下垂。按归档原厂示例 `RoArmM3_moveInit` 先底座与肩、后肘、再腕和夹爪的顺序，调用 `path_trial.sample_path` 与 `scene` 检查假设 J2∈{6,10,15}°、J3∈{155,161,166}°、J4∈{−5,0,5}° 的 27 组下垂起点，其他轴取断电前角度。共 8,019 点，13 组部分点在候选 TCP 范围外，1 组起点附近夹指与底座相交，网格最高 392.99 mm。断电角度无编码器实测，模拟无启动任务、时序重叠及线缆。此项不作为上电许可。[启动情景](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/power-off-initialization.json)

用户报告左白筐外缘距前沿 470 mm，距左边 200 mm。结合旧外尺寸约 100 × 140 mm 推算框中心约 (475,110) mm，待核实框口。TCP 的 X 上限为 450 mm，所用夹持点和 TCP 的距离仅约 8.82 mm，不能在当前位置的筐口中心安全释放。

用户确认断电姿态下夹爪与底座有明显间隙，线未被夹住。模拟中的唯一夹指碰底座情景在起点即已相交，接触集中在第 0～13 点，和目视情况不符。该观察不能确定实际关节角。用户测得左白筐开口约前后 100、左右 140 mm。

### 左筐前距 390 mm、左距 150 mm 的候选布局

提议只移动左筐，朝前 80 mm、向左 50 mm。保持红球和右筐不动。执行 `python3 -B basket_review.py`，按左筐外沿至前沿 390、左沿 150 mm，筐口矩形，估计高 60 mm，外围和顶部留 10 mm，口内另扣 10 mm。右筐仍为估算包络并向后墙及 Y=0 扩展。模型释放球心 (395,160,125) mm。共 118 段 1,384 点，名义几何通过，理想竖直下落时扣除半径和预留量后的开口最小余量 21.5 mm。实测方向误差 16 组应用于释放点，最小筐口投影余量 3.72 mm，球底至上方包络最低仅 1.70 mm。先前前 693 个抓取与提升样本逐点相同，沿用球和桌面风险，**未通过实机下探和抓放验收**。未含弹跳、实际夹紧力、滑移及动态。 [场景](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/scene.json) · [路径复核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/candidate.json)

执行 `python3 -B hover_review.py`，按断电前参考姿态演算空载开夹、底座、四轮 J4→J3→J2，保留 J5。678 个单轴插值点和 175 个端点偏差组合未见碰撞或越界，指尖最低点分别约 111.45、88.45 mm。仅复核存档起点及候选筐位，禁止按该档案直接执行。需分别核对现场、重启起点和授权。[分轴悬停审核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/hover-archived-start.json)。

12:12 KST，用户确认左白筐已按前 390、左 150 mm 摆好，球未动。CAM-001 的 34016、48213 两帧中，左筐区域向左上方移动，球心差约 3 px。仅核对场景一致性，不据此推断毫米级精度。[现场尺寸](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/placement.json)

提取修正路径从球心上方 100 mm 到 30 mm 的 71 个同步插值点，逐点套用 16 组本机方向偏差。到高度差 60、50、40、30 mm 时，沿途指球最小模型余量为 16.32、8.13、1.36、−4.69 mm。若仅作每轴量尺误差 5 mm 的假设，40 mm 段已无法保证净空。该试算不覆盖分轴实际运动、握力和测量误差的真实上限。[上方路径风险](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/upper-approach-errors.json)

12:14 KST，第一次启动后只读请求 10 s 超时，同一地址两次 ICMP 未收到回应。原始预览显示手臂仍垂下，停止连接，用户随后确认提前选择了回复，尚未上电。未发送初始化、重试运动或控制报文。

12:15 KST，CAM-001 显示机械臂展开。用户 12:16:52 确认实际已上电并停稳，无异常。使用 ENV-002 运行 `read_snapshot`，同一 STA 地址三帧一致，间隔 1.044、1.042 秒，无过流、过温和电压告警。J2、J3 分别较关机前减少约 2.90°、2.99°。使用反馈重建模型起点，J6 距闭合约 0.35°。复核 45° 空载开夹 157 点，模型夹指最低 296.75 mm。以之前稳定开度 43.857° 估算后续悬停，分轴 678 点与 175 个终点偏差组合均无碰撞或越界，最高网格约 382.19 mm。开夹后还须以实到值审核。此次只读会话已关闭。[开机反馈](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-121657-750413.json) · [开夹](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/hover-restart-open.json) · [悬停](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/hover-restart.json)

### J6-open-001 · 空载抓取准备

用户 12:19:29 明确授权 J6 空载开至标称 45° 一次并确认能断电。核对原始画面、三帧稳定反馈和 157 点几何后，用原厂 `T=101` 对 J6 单发绝对角 2.35619449 rad，`spd=10, acc=1`，HTTP 200、ok=1。首个会话保存 50 帧反馈后，以退出码 143 结束，原因未明，未完成原计划的连续静止检查。无补发。复核实拍及日志后单独只读三帧，和中断前末帧相同。两次采样间隔 19.92 秒，缺口期间未判定动态表现。实际开度稳定 43.857°，较起点变化 +43.506°，差目标 1.143°。五个其他轴保持不变，无告警。单次授权已用完。实到六轴与悬停计划的空载开夹终点逐轴相符。后续仅允许在新授权范围内按步独立核对，当前尚未下探、夹球或放置。[验证结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/J6-open-001/verified-endpoint.json) · [后续三帧](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-122053-805435.json)

### hover-001 · 空载到球上方 · 部分通过

12:23 KST 用户确认现场正常、能断电并明确授权最多 13 步空载悬停。要求以后同类实验在其在旁看护时直接执行。本段经 CAM-001 确认遮挡消除后开始。按 `原厂 T=101，spd=10，acc=1` 执行 J1 和四轮 J4、J3、J2。每步前核实新姿态、三帧反馈、图像变化和几何，独占写入请求，按反馈检查，单步会话结束后再审核下一步。第 2、3、5、13 步部分预检读到明显变化，发出前中止，待现场画面稳定再检查。每个步骤只发一次，合计 13 条，全数 HTTP 200、ok=1。含超程诊断共 723 个几何采样点，最高区间平均角速度 4.56°/s，未测实机峰值。未报告设备告警。

| 步骤 | 观察 | 处置 |
|---|---|---|
| 4 | J2 前倾 8.965°，超过计划 7 格即 0.615°，伴随 J3 −1 格 | 停发、确认稳定，用户确认无异响、碰擦和拉线。新起点复核 3 种余下路径。后续三次 J2 输入比物理目标低 7 格，实到相对计划依次约 −0.176°、−0.176°、+0.088°，实到上限检查保留。[复核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/hover-001/step-04-J2/geometry-after-stop.json) |
| 12 | J3 抬肘，J4 被动变化 +2 格。中断前末帧至单独复查又见 J3 −6 格 | 关闭该会话，复核三帧稳定反馈和实拍。末步另加入 J4 ±2 格共 132 点检查通过，确认现场清空后才执行最后一步。[复核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/hover-001/step-12-J3/geometry-after-stop.json) |
| 13 | J2 前倾时 J3 −4 格 | 停发，重新只读三帧，完全一致，最终预定步数已用完。保持 4、12、13 步的原始失败记录。约两分半后再读三帧，J2 又增加 1 格，无告警。[复查](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-123522-448789.json) |

12:32:52 的反馈对应开夹对准点约 (307.78, 8.66, 112.06) mm，水平偏差 14.05 mm，高于估计球心 93.56 mm，夹指模型最低点距桌 105.06 mm。未直接测量实物高度。红球留在桌面，未抓取或投放。由于标称侧向间隙只有约 6.00 和 7.37 mm，需要定位和校准补证，继续禁止按整段下探。[分步汇总](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/hover-001/summary.json) · [末次稳定读数](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-123252-161436.json) · [空载撤离试算](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150/withdraw-review.json)

12:39:12 KST，用户确认沿用之前实测每格 19 mm 的棋盘格。再次用 `read_snapshot` 只读三帧，与 12:35:22 一致，无设备告警。按反馈估算夹指最低 104.59 mm。对 118 段候选的开爪下降末点计算各轴每格影响。如果带着悬停时 J1 少转的 26 格继续下降，即使 J2～J4 都准确，模型球心横向仍差 12.52 mm，固定指与球会重叠约 6.53 mm。该结果只作风险诊断。下一次接近应先在高位校正底座方位并复核实际球位。[只读证据](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/passive-123912-706188.json) · [末点敏感性](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/hover-001/end-sensitivity.json)

### withdraw-001 · 空载撤离与高位收爪

用户 12:44 KST 确认清场、能断电，授权最多 12 步空载撤离及高位空载收爪最多 2 步，之后明确要求在其现场看护下直接推进试抓。撤离采取 4 轮 J2 回抬、J3 回落、J4 抬腕，保持原厂单轴 `T=101, spd=10, acc=1`，每步从新反馈复核几何、画面、姿态及告警。J3 输入比物理目标少 7 格。首次回抬未到位，重新筛查 4 种路径，余下 J2 每次回抬幅度上限按 129 格即 11.34° 缩短，未增加动作。高位从 43.86° 分两次收夹，实到 23.47° 和 0.62°。14 条请求各发一次，均 HTTP 200、ok=1，无设备告警。含额外诊断共 855 个发前几何点，最高观测区间均速 4.51°/s。12:53:00 末次停稳，模型关节角约 (4.39,7.38,92.29,1.93,0.09,0.62)°，夹指最低点估计离桌 264.19 mm。未夹球，动作次数已用完，Action Adapter 锁定。[撤离汇总](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/withdraw-001/summary.json) · [空夹复核](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/withdraw-001/stow-review.json)

第 1、4、7、10 步 J2 回程分别少抬 3.96°、4.04°、3.52°、3.25°，触发终点偏差检查。第 5、8、11 步 J3 运动时非目标轴变化触发停发，稳态分别出现 J2 −3、J4 −1 格，J4 −2 格，J2 −2、J4 −2 格。7 次均保留原始拒绝并关闭当次会话，另用三帧只读、现场画面和余下路径复核。第 5 步用户确认现场正常，之后出现遮挡，清场后继续。第 11 步发前因画面变化中止过一次，确认无请求文件且画面稳定后才执行。三次监测中断期间的运动、峰速和制动均未验证。关节到位误差影响下探，不得按标称轨迹盲发。

### M3S-002.1-PARK-001 · 断电事件与正常关机参考

12:54 KST，用户报告高位断电立即下落。12:55 用户确认无人受伤、已断电自行停稳。12:55:54 用户要求以后先到当前收拢姿态再正常断电。助手在未确认失电承重时提示高位断电，处置有误。高位收爪终点不能作为正常关机位。下落后画面中有人接触连杆，最终姿态仅作用户指定参考，无法据此还原下落轨迹或判定支撑。断电后未尝试重连、上电或控制。见[处置和恢复条件](SAFETY.md)。

12:56:22 CAM-001 原图帧 99418，保存本次 Vision 原始分辨率选区 PNG，覆盖机械臂、球和两筐。窗口 [0,0,450,760] 内 1.4 s 三个取样帧两段灰度绝对差大于 32 的比例为 0.107% 和 0.125%。机位、接触与负载能力不能由该比例确定。关节反馈不存在，关机目标角度保持空值。[实拍](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/park-reference.png) · [元数据及哈希](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/reference.json)

复用 `BALL-002` 的 URDF、SRDF、`path_trial.scene` 与当前白筐场景。假设 J1、J5、J6 沿用失电前读数，对 60 种折回组合做静态筛查。31 种超出候选工具中心点范围，其中 5 种夹爪或腕部会碰底座。其他 29 种只通过单姿态的模型检查。所有组合都不是断电实测值，无夹持力、重力稳定性、线缆、支撑和路径结论。单幅投影尝试在不同基准间产生明显差异，未采纳为控制输入。[模型筛查](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/fold-screen.json)

新增只读外形对照，可在项目目录用 `python3 -B -m m3s.offline.park_reference /mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-ERR-001/raw.jpg` 查看前伸档案的对照结果。另用新帧 104202 复核，夹爪局部暗区交并比 0.989，前伸档案仅 0.042。4 个无效输入被拒绝。输出始终不授权断电，不连接机械臂。[对照记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/visual-comparison.json)

另以失电前最后已知高位和两组对照起点，检查单独继续折肘的几何后果。共 806 点，三条假设路径均先越过工具中心点前向 100 mm 下限，其中两条在继续向模型限位靠近时出现夹爪碰底座。排除用单一折肘命令追求照片外形。未将任何假设值保存为实机目标。[单轴风险诊断](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/fold-sweep-diagnostic.json)

### CAM-001.8-TABLE-001 · 2026-12-17 · 用户俯拍与抓取复审

13:05 保存用户提供的四张照片。CAM-001 的棋盘受遮挡，改用用户[俯拍原图](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.8/CAM-001.8-TABLE-001/board-overview.jpg)做一次离线估算。[计算存档](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.8/CAM-001.8-TABLE-001/measure_photo.py)以 Python 3 执行，使用 19 mm 方格和 54 个角点。同一棋盘内部留出 27 个角点的均方根误差约 0.074 mm，无法代表桌面其他区域的误差。假设主点居中且无畸变，仅供交叉核对，未写入 CAM-001 外参。

[估算结果](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.8/CAM-001.8-TABLE-001/measurement.json)得到球径约 37.93 mm，沿用实测 37 mm。前沿至球外皮约 331.5 mm，左桌板外侧或柜板内侧至外皮分别约 355.1 或 341.2 mm。不同基准相差约 14 mm。沿用近似底座偏置 45、380 mm，候选球心变为 (305.0,6.4,18.5) mm，较尺量估算偏移 (−8.5,−15.1,0) mm。

在 [BALL-003](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003) 中执行 `python3 -B photo_review.py`，以历史开机三帧为起点，沿用 BALL-002。新[候选](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/photo-table-001/candidate.json)共 118 段 1,370 点，名义几何通过，筐沿最小模型余量 10.12 mm。历史悬停位置与新目标模型平面残差 (2.80,2.30) mm，不能证明已对准。若球实际仍在旧目标，固定指会重叠约 8.52 mm。代入已有偏差的 16 组均提前碰球，其中 8 组触桌，模型最低约 −8.75 mm。未通过实机接近审核，未发送，末端高位不可作关机位。

### M3S-NVS-001 · 2026-12-17 · 已核对命令，实机擦除未执行

[命令、证据与当前限制](M3S-NVS-001.md)。WSL 未枚举到可用 USB 串口。准备了 Windows 只读端口检查入口。未开串口或操作机械臂。

### M3S-PHONE-003 / M3S-WEB-006 · 2026-12-17

[定点通信复查](M3S-WEB-001.md)通过，设备新推送仍有末端异常。按用户指令[重建看板并验证手机配对](M3S-PHONE-002.md)，真实触摸未启用。隔离页面复现开关记录器对照，12 个按键请求相同。取消时可能没有松开信号。未验收实机运动。

### M3S-WEB-005 · 2026-12-17 · 只读复查和离线模拟已完成，故障未排除

[操作、命令说明、证据和待办](M3S-WEB-001.md)。清除配置后再读两次，均与清除前相同。主机模拟了五种舵机反馈情况及两组末端目标换算。随后用户自行重启，ST 关闭，已停稳，未验收运动。M3S-WEB-005-UI 记录手机显示 R=3.14、G=0.00，离线验证旧页面断线后可保留该显示。

### M3S-WEB-004 · 2026-12-17 · 电脑通信通过，运动未验收

[记录与证据](M3S-WEB-001.md)。电脑读取主页，核对十二个按键，提交一次反馈查询并收到对应回包。J5、J6 反馈异常，暂停运动。用户选择清除已保存的 Wi-Fi 文件，15:07:59 收到文件已不存在的回执。未擦除 NVS，未重启。

### M3S-WEB-003 · 2026-12-17 · 手机按键异常与直连

用户已确认停稳及人员安全。 [离线对照与手机直连](M3S-WEB-001.md)核对原厂示例的 12 个关节键和 120 种跨轴顺序。仅在模拟的首次松开缺失条件下，第二键松开后前一轴目标仍继续变化，现场原因未核实。电脑未连设备，未重启看板，运动暂停。用户选择手机直连 AP。

### M3S-WEB-001 · 2026-12-17 · 手机控制与最终姿态

用户希望正常关机前先 INIT。[模型对照](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/init-comparison.json)显示示例 INIT 仍悬空，防坠验收待完成。通过本地原厂 0.84 源码和公开文档核对按钮，[中文速查](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-001/RoArm-Web-Guide.pdf)已核实为一页。Torque OFF 路径有主动运动与卸力风险，见[按键与证据](M3S-WEB-001.md)。安全恢复后用户手机控制，电脑仅按用户示意被动读取并保存最后停稳姿态。历史档案有 STA 地址，示例可向多个连接广播。实机两端并用和新末位读取尚未验证。事故后无机器人连接或指令，Action Adapter 保持 LOCKED。

### M3S-PHONE-002 · 2026-12-17 · 电脑网页显示手机按键

[删除与历史验收记录](M3S-PHONE-002.md) · [97.5 秒只读记录](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/review/index.html)。单次原厂状态推送加 CAM-001，1,879 帧，97 组全部在接收时差 50 ms 内有配图。进程中断后恢复文件并校验，未重新连接。原厂通道不能确定手机点击。独立按键看板实现模拟和正式来源隔离，手机真实页面联测仍未证实。

**M3S-PHONE-002-PAUSE · 14:19 KST**　用户要求暂停手机至电脑的传输，恢复原厂网页独立使用。F 盘启动入口停用，扫码页面已停用脚本，原件逐字节核对保留。未发送硬件动作。既有 Windows 进程退出状态和手机实机操控未验证。

**M3S-PHONE-002-REMOVE · 14:39 KST**　随后按用户要求删除按键同步程序和测试页。已检查 19 个文件及空部署目录已移除，保留示教和历史反馈。旧电脑看板地址拒绝连接。用户表示已在浏览器删除，截图未显示书签列表。通信异常的原因未确认。

### M3S-PHONE-001 · 2026-12-17 · 手机手动首次入筐

[完整记录](M3S-PHONE-001.md) · [129 次按键与 5 份预测](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/teaching.html)。用户确认后段完成抓放，14:00:24 可见球在上方白筐。前段电脑记录 10,382 帧、532 组反馈，成功段无连续关节数据。未自动抓放或复刻。下方是早期准备阶段记录。

用户确认三星手机，仍断电停稳。按最新要求改为全程记录手机操作、机械臂反馈和 CAM-001 画面，接入 SmolVLA 旁观。现场视觉编码和历史配对前向均通过，动作输出锁定。未接通实机，手机双端验证和抓放未执行。[采集方式、结果和剩余限制](M3S-PHONE-001.md)
