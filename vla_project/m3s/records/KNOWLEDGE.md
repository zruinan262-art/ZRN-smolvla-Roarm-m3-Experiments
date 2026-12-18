# 官方接口与标定知识

## M3S-001.1.3 · 固定固件接口

Waveshare 示例包 `RoArm-M3_example_20260701.zip`，SHA256 `a28247fee0bbb65cc034ff206031b8700d2b1ec8e3a1fa4b1a5a7365c55f1a57`。沿用 CALIB-SEARCH-001 的固定来源，本次在内存复核公开包。当前设备烧录版本待现场读取。[官方固件包](https://files.waveshare.com/wiki/RoArm-M3/RoArm-M3_example_20260701.zip)

| 类别 | 0.84 静态证据及使用范围 |
|---|---|
| 本机版本观察 | `RoArm-M3_example.ino:55–66` 启动时把 `version: 0.84` 写到 OLED。现场优先拍摄开机画面，版本窗口短。已审计 SDK 与命令头未确认通用版本查询帧。OLED 读不到时标记待核实 |
| 通信 | `Serial.begin(115200)`，ESP32 默认 8N1，SDK 同为 115200 和 pyserial 默认 8N1。设备端 `uart_ctrl.h:396–403` 按 LF 分帧，每行一个 JSON，`T` 为类型。开串口本身可能改变 RTS/DTR 并导致复位，取决于板和主机 |
| 只读状态请求 | `T=105` 报文以 LF 结束。该请求写入主机串口，但固件处理路径只读舵机反馈并返回 `T=1051`；原始弧度字段按 `b,s,e,t,r,g` 对应底座、肩、肘、腕俯仰、腕滚转、夹爪。`uart_ctrl.h:60–63` 与 `RoArm-M3_module.h:650–661` |
| 配置或状态写入 | Flash 写入、Wi-Fi 设置、开机任务、扭矩 `T=210`、急停复位 `T=999`、重启 `T=600` 均会改变状态。重启和开机任务可引起机械运动 |
| 运动与停止 | `T=100` 回初始位；`101/102` 弧度关节控制、`104/1041` 笛卡尔控制、`106` 夹爪、`121/122` 角度关节控制均可引起运动。`T=0` 为固件急停标志，停止语义参见 [安全记录](SAFETY.md) |

SDK `roarm.py` 构造时直接 `open()`；反馈和运动 API 有不同调用路径。`common.py` 对 M3 的 SDK 夹爪反馈用 `π−g`，SDK 角度 getter 再转换度数。现场记录原始 JSON 弧度与 SDK 输出的来源，明确 J3 偏移和 J6 反向在哪一层处理。一次静止反馈只验证通信与字段契约；轴向、机械零点、可用行程和夹爪毫米开度由本机标定确认。[官方 JSON 通信文档](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)

## 独立标定与数据采集路线

1. M3S-001.2 先验收设备、电源、物理停机、版本、串口标识和静止六维反馈。
2. 后续经现场授权按单轴、低速、小幅记录参考姿态、轴向、零点、范围与重复性。夹爪单独配对 wire 角、SDK 角和实测指尖间距，标注末端模式和工装。用版本化本机标定表保存原始数值、照片与单位。
3. 复用 VLA-DEV-005 单个固定相机、一件物体、固定托盘路线。保存相机内外参、标定板尺度、时间戳及独立验证点。示教前核实现场采集入口、Stop 和失联行为。
4. 首个真实 episode 用于验收采集链。独立保存 RGB、6D 实测状态和 6D 示教绝对目标，记录各自时钟以及原始线协议到数据集单位的转换版本。用现有 `EpisodeCapture`、LeRobot v2.1 和 `check_data_quality` 播读验证，复用失败标记与按 episode 划分。独立于历史第三方资源。

## 2026-12-16 · 原厂 Web 被动遥测

复用 `/mnt/f/VLA_Resources/RoArm-M3-S/Official` 下已下载的 `documentation/JSON-Command-Control.html`、`documentation/RoArm-M3-S_Python_HTTP_Request_Communication.html` 和 `firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example`。旧 HTTP 示例使用 `GET /js?json=...`。本地 20260701 源码的 `http_server.h` 中，根路径 GET 直接返回页面，`/ws` 的事件处理为空，`pushTelemetry()` 定期主动广播。读取端连接 `/ws` 即可接收状态。该示例的 `/js` HTTP 回应是入队确认，指令反馈由主循环另行广播。

| 消息 | JSON 字段与单位 |
|---|---|
| `T=-15` 六关节和末端 | `b,s,e,t,r,g` 为 JSON 数值，单位 rad，依次是底座、肩、肘、腕俯仰、腕滚转、夹爪。固件基座坐标 `x,y,z` 以 mm 表示。末端倾角 `tit` 以 rad 表示，示例算法见 `RoArmM3_module.h` 的 `RoArmM3_computePosbyJointRad()` |
| `T=-15` 告警 | `Stalltor` 和 `Stalltep` 为 JSON 布尔值。示例的 Web UI 将它们分别显示为过流和过温。此示例的温度判定代码被注释，`false` 只代表设备回报的标志。整数 `Stallvol` 为 0 无电压告警、1 电压偏高、2 电压偏低 |
| `T=105` → `T=1051` 静态审计 | 官方文档给出专用反馈查询。固定示例的分支只读舵机并算正运动学、串行化反馈。响应另含 `tB…tG` 原始负载、`torswitchB…torswitchG` 扭矩开关状态和 `v`（0.01 V）。本轮通过被动遥测满足状态读取，保留该查询为静态审计结果 |


复用入口为 [readonly_state.py](../readonly_state.py) 的异步 `read_snapshot(host, samples=1, timeout=8.0)`。本轮复用 ENV-002 的 Python 3.10.12 和 aiohttp 3.14.5。`ArmState` 提供六维原厂弧度、毫米坐标、倾角、告警及本机接收时刻。ROS2 和 LeRobot 可共享此输入，后续按各自接口在上层应用关节映射和时间转换。三帧现场间隔约 1.07–1.09 秒，结合示例的 1 秒广播周期，当前读数支持状态展示和静态核对。高频采集和同步须另行验收。
