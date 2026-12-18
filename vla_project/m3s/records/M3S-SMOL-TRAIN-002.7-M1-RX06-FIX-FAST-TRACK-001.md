# M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001 · 六轴状态与摄像头同步实测

2026-12-18 KST · [上轮 RX06–08 失败凭据](/home/robotuser/roarm_ws/vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-08.md) · [代码](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/) · [F 盘独立实验目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/) · [中文报告](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/report.html) · [同步回放](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/review.html) · [校验清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/SHA256SUMS)

**RX06 通过，RX07 未达到 10 Hz，RX08 完成 53/100 组主机配对。** 本轮授权的唯一连接已经关闭。暂停在 `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`。M1-C 未完成，不进入 M2。历史 RX03、RX04、RX05、RX06–08 的结果、原编号和暂停点全部保留。

## MANUAL / AUTH · 本轮现场条件与权限

- 00:22:58 KST 用户回复 1，确认上次越限后供电稳定、无异常、原扭矩状态未变，现场监护、承托防坠、净空和物理停止条件仍有效。没有额外的电源仪表读数。复验沿用 [7–12.6 V 供电范围](https://docs.waveshare.net/RoArm-M3/Precautions-Before-Use/)和原有六轴扭矩字段均为 1 的检查。未操作供电。
- [现场确认与授权](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/onsite.json)绑定[软件和离线检查摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/verified.json)。以固定的 Windows 启动脚本走平台专项审批，未扩展通用解释器权限。沙箱与既有专用入口保持不变。旧预览因 MJPG 解码错误自行退出。确认旧会话已关口和停止后，新进程重新核对 CAM-001 身份，确认连续读帧和浏览器显示后才进入实机步骤。
- [开口前枚举](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/metadata.json)和刚开口前的复查一致，唯一 COM4，USB 10C4:EA60，CP210x，签名驱动 silabser 11.5.0.417，oem88.inf，服务 Running。未发现所查常见客户端。占用情况由本轮唯一的独占打开成功最终核实，未另开串口探测。
- 00:33:02.828 至 00:33:14.703 KST。115200、8N1。DTR/RTS 初始驱动报告 0/0，201 次接收线程轮询和写前检查未报变化。没有主动切换控制线、清空队列或写设备配置。启动观察 1.5 秒，未接收到启动签名或舵机告警，356 个画面变化监测样本未触发阈值。无法排除未被观测的电气瞬态、小幅运动或复位。软件关口无法机械制动。
- [尝试凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/attempt.json) · [原始发送](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/tx.bin) · [打开与关闭记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/handle.json) · [结束凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/finished.json)。只发 `{"T":105}` 加 LF，RX06 1 条，RX07 与 RX08 共用 53 条，总计 54 条、540 B。无重发、重连、运动、扭矩操作、开合、回零、初始化、固件修改、训练、云资源或 Git 写操作。

## AUTO · RX06-FIX-001 接收故障定位

| 问题 | 证据与处理 |
|---|---|
| 历史错误 | RX03 报错时驱动队列有 29 B 未读。上轮 RX06 的 4 块分别为 64 B，累计 256 B，发送后 54.920 ms 报 0x0002。报文缺尾。按 [ClearCommError 文档](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-clearcommerror)，CE_OVERRUN 表示字符缓冲越限且字符丢失，与 0x0001 CE_RXOVER 分开处理。现有证据无法唯一定位硬件、驱动、主机调度或 USB 条件。 |
| 应用长度与分块 | 旧版 ReadFile 请求上限 4096 B，逐块追加，单行上限 2048 B。旧版离线成功接收 101 个 1024 B 报文，没有 64 B 分包或 256 B 截断约束。本轮 RX06 分块为 128、1、63、1、63、1、63、1、3 B，跨过 256 B 后继续接收，完整 324 B。 |
| 微雪示例 | [官方 Python 串口示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/python_demo/RoArm-M3-S_python-extracted/RoArm-M3-S_python/serial_simple_ctrl.py)第 7–31 行使用独立线程、in_waiting、动态缓冲和换行拆包。示例允许交互式任意写入并忽略部分解码错误。本项目固定写入，严格校验每个字段和编码。只读对照[已存 pySerial 后端](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-USB-001/serial-python-deps/serial/serialwin32.py)，未采用其开口清队列、控制线配置和只查看队列长度的做法。 |
| 改动 | [接收与分发](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/reader.py)和[Windows 句柄适配](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/port.py)复用原有唯一句柄、固定写入、安全阈值与状态机。持续 ReadFile，采用[首字节返回超时模式](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commtimeouts)。动态保存原始字节，最多 512 块待处理，保留换行边界和接收单调时刻。读后、写前和关闭时核对驱动标志，异常锁存，不将受损字节计入有效状态。 |
| 主机缓冲 | [SetupComm](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setupcomm) 的大小是请求值。本次申请接收 65,536 B、发送 4,096 B，[COMMPROP](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commprop) 实测当前接收队列前后均为 640 B。未证实扩大缓冲生效。COMSTAT 采样期间最大待读 128 B。 |
| 调度与负载 | 本次读线程无 GUI、模型、同步日志和磁盘写入。[采集主程序](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/runfix.py)将 JPEG 暂存在内存，关闭后再集中导出。旧版已将界面与主要采集线程分开，未找到磁盘写入导致旧故障的证据。新线程 1,323 次读，1,378 次队列检查，615 个非空块，队列峰值 6。块分发延迟均值 1.263 ms，P95 2.488 ms，最大 12.874 ms。读调用最长 31.958 ms，相邻读之间最大间隔 8.528 ms，含主动交接。 |
| 结论 | 驱动累计接收 17,496 B，与原始文件和 54 × 324 B 一致。帧、越限、溢出、奇偶错误增量均为 0。本轮未复现 CE_OVERRUN，仅能确认此次接收完整。单轮同时改变多项主机行为，不能把历史故障归于某个因素或宣称永久修复。 |

### 离线验证

[解析矩阵](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/matrix.json)覆盖 256、311、350、512、1024 B，固定 64 B 及随机分块，5/10/20 Hz 虚拟调度共 30 组合、360 包。另测截断、字符丢失、乱码结构、缺字段、超时、复位、设备告警、扭矩异常、低压和真实错误位注入。12 组反例、9 组线程故障及[8 个边界检查](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/extra.json)按预期拒收或停止，包括完整 311 B 与越限同轮出现。无校验码的协议仍无法辨认恰好形成另一合法数值的所有字节损坏。20 Hz × 1024 B 仅验证软件，115200 8N1 下含 10 B 请求的理论线时已约 89.76 ms。

[并行模拟](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/load.json)使用合成图像、ROI、模型显示和虚拟串口，首包加连续 100 包全部有效。模拟数据仅用于软件检查，独立放在 checks 下。

## AUTO · RX06 单次真实复验通过

00:33:04.3438656 KST 发出首条查询。完整 [T1051 首行及后续原始 JSON](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/T1051.jsonl) 共 54 行，每行含 CRLF 为 324 B，JSON 本体 322 B。首包完整响应延迟 48.0006 ms。电压 12.12 V，扭矩开关全 1。XYZ 为 (350.925853, 11.308496, 193.325072) mm，俯仰 0.09817477 rad。

| 轴 | 报文 rad | 报文角度 | 开度或关节显示角 | 连续阶段原始负载范围 | 扭矩字段 |
|---|---:|---:|---:|---:|---|
| J1 | 0.032213597 | 1.84570° | 1.84570° | −92 至 −92 | 1 |
| J2 | 0.032213597 | 1.84570° | 1.84570° | 100 至 100 | 1 |
| J3 | 1.621417693 | 92.90039° | 92.90039° | 148 至 148 | 1 |
| J4 | 0.015339808 | 0.87891° | 0.87891° | 56 至 56 | 1 |
| J5 | −0.007669904 | −0.43945° | −0.43945° | 36 至 36 | 1 |
| J6 | 3.130854788 | 179.38477° | 0.61523° | −20 至 −20 | 1 |

J6 沿用项目开度 π − g = 0.010737866 rad。角度、负载和 XYZ 在所有应答中相同，六轴波动极差均为 0°。电压 12.09–12.12 V。原始负载不换算成电流或力矩。[本地微雪示例查询分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/uart_ctrl.h)第 60–63 行先读舵机再返回状态，[反馈组装](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h)第 625–681 行的 J2 负载取双舵机差值。未读取、匹配或更改板载固件。报文无逐轴成功位、序号、采样时刻、温度或电流，禁止将应答频率等同于逐轴更新率。

用[本地示例几何参数](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_config.h)与示例正解核对，所有报文 XYZ 的数学复算残差小于 0.000001 mm。示例高度以肩部为参考，URDF 回放的世界坐标末端为 (348.305, 11.223, 315.175) mm，扣除肩部高度 123.059 mm 后与板端仍相差约 2.888 mm。此项只解释不同坐标表示，没有标定 TCP 或外参。

## AUTO · RX07 时间窗口完成，10 Hz 未通过

- 连续窗口 10.000 秒，计划 100 次，实发 53，收到并有效解析 53，已发请求丢包率 0%，计划缺失率 47%。首尾时间差法 5.25641 Hz，同时给出按完整窗口计数的 5.30 包/秒。旧版字段 rx07_complete 只表示窗口走完，新增统计字段 rx07_target_passed 为 false。
- [独立核验](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/independent.json)逐项分类全部跳过的时段。38 次在距前一实际发送 87.133–94.760 ms 时触发 95 ms 间隔保护，另 9 次检查时已晚 15.852–29.319 ms，超过 15 ms 期限。各跳过时段开始前至少 31.764 ms 已收到上次完整应答。未发生请求叠加。新的接收线程等待交接、操作系统定时、Python 线程及 UI 负载对每次延迟的独立贡献未分离。
- 对 38 个过早检查的时段逐项按原时间戳推算，若等至最小间隔满足，剩余期限最少还有约 3.017 ms。该推算不能证明重新调度一定全部成功。另 9 个迟到时段不能补发。[采后调度修正](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/schedule_candidate.py)仅允许合成模式，保留原有最小间隔、期限与错误检查。临近目标时刻且无未完成请求时，短轮询待读队列以避免新起长阻塞读，等到发送间隔满足后检查。
- [并行负载对照](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/checks/schedule-sim.json)在 WSL 以 15.5 / 31 ms 模拟空闲阻塞，原逻辑 89/100，候选 100/100、10.00342 Hz，6 种故障照常停发。调试中发现候选待发轮询对合成应答产生超时，已限定在无未完成请求时使用，修正后通过。未对实机二次开口。若下一轮 10 Hz 仍不稳，可另行评估 5 Hz。当前没有做 5 Hz 实机试验。

| 连续指标，单位 ms | 平均 | P50 | P95 | 最大 | 标准差 |
|---|---:|---:|---:|---:|---:|
| 请求到完整响应 | 49.173 | 49.218 | 53.257 | 56.703 | 2.705 |
| 发送间隔 | 190.359 | 199.215 | 291.594 | 299.774 | 52.530 |
| 接收间隔 | 190.244 | 197.000 | 291.591 | 299.042 | 52.825 |
| 接收间隔相对 100 ms 的绝对抖动 | 90.650 | 97.000 | 191.591 | 199.042 | 52.126 |
| 选帧间隔 | 99.876 | 96.239 | 143.845 | 144.011 | 28.465 |
| 主机配对时间差 | 16.852 | 17.692 | 28.567 | 36.514 | 8.909 |

## AUTO · RX08 主机同步部分通过

- CAM-001，05A3:9230，DirectShow 1920 × 1080 MJPG，正式 ROI (560, 4, 1328, 1055)。连续期收到原始图像 299 张，原始速率 29.84760 FPS，源帧序号无缺口，实际选帧 100/100，10.01239 FPS。ROI 灰度均值 105.967 / 255。另有一幅 RX06 前置观测图，不计入配对。
- [同机时钟记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/clock.json)中 QPC 频率 10 MHz，对齐到 Windows 单调纳秒，开始、开口前及结束偏移均为 −50 ns，最坏测量半窗 550 ns。使用 WriteFile 前、读完换行的 ReadFile 返回、原生图像回调三个时间点。WSL 仅离线分析。曝光与逐轴物理采样偏差未知。
- 每 100 ms 只用同一时段内收到完整应答之后的首张合格图片，限 50 ms。无查询时只选离时段中心最近的图像。未补值、未插值、未复用状态或图像。按 100 个计划时段，≤10/25/50 ms 各 14/45/53 组，即 14% / 45% / 53%。按 53 个有效应答分别为 26.42% / 84.91% / 100%。有 46 张图像偏离时段中心超过 15 ms，既配对且中心偏差 ≤15 ms 的有 9 组。
- 实测预览期间保留 35 个带关节信息的界面状态快照，快照是抽样证据，不能证明每个状态均在浏览器绘制。关闭串口后清空实时角度，保留摄像头和 ROI。已在脱机浏览器验证首尾及中间有值、缺值时段，播放暂停、角度和负载、ROI、五个禁用按钮。[截图](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/review.png) · [回放验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/browser.json) · [报告宽度检查](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/report-browser.json)。

## 数据完整性与交接

[原始 JPEG](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/source/) · [选帧](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/images/) · [裁剪](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/roi/) · [六轴 CSV](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/joints.csv) · [同步 JSONL](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/sync.jsonl) · [性能](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/stats.json) · [六轴图](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/analysis-001/joints.svg) · [原始字节往返摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-fix-001-20261217T152209Z/one-connection/data/rx-proof.json) · [独立回读程序](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_fix_001/verify_data.py)

原始接收 SHA-256 为 `a6791e6603ba407aeb663a7b0044cc87fc28b6bc704247679d34f377c9dac33f`，DPAPI 当前用户往返通过，逐字节与已验证 JSONL 相符。54 个 CSV 行对齐请求时间和六轴值。299 个不同的 JPEG 摘要，结束标记后仅有 0–7 B 零填充，保留原样。100 个 ROI 独立重编码比对通过。样本限定为 REAL_STATIC_OBSERVATION，动作目标 0，训练资格 false。清单排除活动预览心跳、仍由预览进程持有的日志和临时目录，另存封存时快照。checks 下合成数据与实测分开。

**精确暂停点**为 `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`。本轮授权用完，不再查询，不恢复、不重连。当前无需人工操作。下次继续须由用户重新确认现场状态并单独授权一次静态复验，先将调度修正与新实验目录和新权限绑定。10 Hz、配对覆盖、逐轴新鲜度和物理时间精度仍需实证。维持 CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED 和 C 盘清理暂停。
