# M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 上电被动接收与同步观测

2026-12-17 KST · [RX05 准备与历史暂停点](M3S-SMOL-TRAIN-002.7-M1-RX05.md) · [RX04](M3S-SMOL-TRAIN-002.7-M1-RX04.md) · [独立核验](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/rx05-actual.json) · [真实静态回看](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/review.html) · [第 50 帧](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/real-ui.png) · [逐帧时间表](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/timeline.csv)

**已验证**　上电条件由用户现场确认。COM4 只读开闭各 1 次，完整接收窗口，RX 0 B，TX 0 B，机械臂指令 0 条，100 张相机帧已独立解码。**未验证**　真实六轴更新率、轴角、供电读数、扭矩、过温过流、舵机健康和物理同步。100 槽均为 `NO_FEEDBACK`。没有有效关节样本或训练动作标签。

## RUN-001-A · MANUAL / AUTH · 本次权限已用完

用户已完成现场检查，报告上电后稳定无异常，单独授权 COM4 一次、被动接收 10 秒、同步相机和显示、F 盘存档及结束关闭。电源状态来自用户，软件没有独立测量。无任何主动查询、运动、卸力或复位授权。[授权范围](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/onsite-authorized.json)、[启动收据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/launch.json)和[进程入口](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/begin.json)摘要已核对。历史凭据不可复用。

## RUN-001-B · AUTO · 执行记录，仅供追溯，禁止重跑

- 使用 Windows 相机环境及 [单次启动器](../../smolvla/static_m1/rx05/launch_once.py)。下行中的 `-I` 隔离环境，`-B` 不写字节码，`-X utf8` 固定编码。预期先加载正式 ROI 并验证浏览器刷新，再检查设备、接收和关闭。
- 首次软件启动在导入 `timeline` 时失败，尚未进入设备预检和实例目录创建。[保留原错误与版本](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/startup-01/launch.log)。仅在 [powered.py](../../smolvla/static_m1/rx05/powered.py) 导入前显式加入脚本所在目录，离线验证隔离模式导入、更新摘要和绑定。未放宽单次限制。[实际启动日志](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/launch.log)及[一次性开口记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/attempt.json)可核对。
- 已执行的固定入口为 `'/mnt/f/VLA_Resources/Camera/CAM-001/Software/win-camera-env/Scripts/python.exe' -I -B -X utf8 '\\wsl.localhost\Ubuntu-22.04\home\robotuser\roarm_ws\vla_project\smolvla\static_m1\rx05\launch_once.py'`。CAM-001 从原预览交接到 RX05 中文只读窗口。采集后相机继续预览，采样停止，串口不会重连。运行期本机地址为 [预览](http://127.0.0.1:59860/)，窗口关闭后地址失效。

## RUN-001-C · AUTO · 实测

| 项目 | 实测结果 |
|---|---|
| [COM4 凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/receiver.json) | 首尾 CP210x 10C4:EA60、silabser、实例与映射匹配，PnP OK。独占 GENERIC_READ，115200 8N1。23:53:08.018 至 23:53:18.023 KST，句柄 10 005.328 ms，接收循环 10 000.425 ms，同步窗口 10 000.000 ms |
| 驱动与数据 | 主机读取 5 893 次，接收 0 B，驱动 RX、TX、帧错误、溢出、校验错误增量均为 0，应用发送 0 B。99 次驱动控制线轮询无变化，DTR/RTS 观察值 0/0。无可供判断的启动或告警文本。无法排除复位或引脚瞬态，RX04 的 12 号及更早 16、17 号问题未证明消失 |
| [图像](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/camera1.json) | CAM-001 05A3:9230，DSHOW，1920×1080 MJPG，正式 ROI (560, 4, 1328, 1055)。窗口 295 条读帧时间，首末间隔法 29.5381 FPS。10 Hz 的 100 槽全部有图，空槽 0%，按 99 个间隔实测 9.99221 Hz，不据此判定传感器硬件丢帧率 |
| 采样 | 选帧平均间隔 100.078 ms，P95 127.201 ms。偏离目标槽中心超过 15 ms 的有 16 帧，绝对偏差最大 31.512 ms。解码后全图及 ROI 平均灰度分别为 105.34、135.18（0–255）。时间为同一 Windows 时钟的主机读回时刻，另存 UTC 纳秒 |
| [时间窗](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/window.json) | T1051 为 0 包，J1–J6 未知，主机配对 0/100。六轴实际频率、主机到达差、逐轴新鲜度和物理同步均未知。10 Hz 只代表相机采样目标。未生成动作、占位角度或训练数据 |
| [预览证据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/live-snapshots.jsonl) | 接收期间可见回执 70 → 161。关闭后继续刷新。执行、重放和示教按钮禁用。接收关闭瞬间为 99 帧，最后一个已在窗口内读取的候选帧于归档提交，[结束收据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/finished.json)为 100 帧、CLOSED、1 次尝试及 1 次成功关闭。F 盘复核时约余 428.13 GiB |

## RUN-001-D · AUTO · 独立复核

1. 在项目根目录执行 `vla_project/smolvla/env/bin/python -B vla_project/smolvla/static_m1/rx05/archive.py`，只在 WSL 读取本次真实归档并首次生成自包含只读回看。107 个[清单文件](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/data/manifest.json)摘要、100 个 1920×1080 JPEG 帧包、窗口重算及 CSV 核对通过。
2. 使用 WSL 项目解释器 `-B` 调用 `review_rx.verify`，核对 [关闭句柄记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/handle.json)、接收归档及结束摘要。24 个固定源文件与准备清单一致。空流 SHA-256、零发送、设备身份、100 行无关节值和无标签均通过，结论为 `SILENT_WINDOW`。
3. 使用 `TMPDIR=/dev/shm node -` 在隔离网络的 Playwright Chromium 中打开本次真实回看，检查 1、50、100 帧。原图与正式 ROI 内区逐像素一致，六轴均留空，状态无反馈，时差未知，五个操作按钮禁用。[检查记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/real-ui.json)无外部请求或脚本错误。所有实测资料均在 [F 盘目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/one-passive-observation/)。

## RUN-001-E · STUDY / AUTH · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[本机示例配置](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_config.h#L10)默认 InfoPrint=1，[循环](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_example.ino#L213)在模式 2 输出连续反馈。现场固件和配置未知，静默不能单独确定原因。停止重复被动测试。

若用户要继续，先重新确认现场稳定、净空、防坠承托和物理停止条件，告知[串口开口复位风险](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)及[再初始化可能运动](https://docs.waveshare.net/RoArm-M3/Introduction/)，单独取得重新打开一次 COM4 和发送一次 `{"T":105}` 的明确授权。[厂商协议](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)与[本地分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/uart_ctrl.h#L60)指向状态应答 T1051。该查询尚未发送。单包只能检验应答，[示例读取失败](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L92)时可能残留旧位置，[状态报文](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L648)没有逐轴成功位和采样时间。若有复位或设备告警，停止并关闭，不重试。连续轮询、改反馈模式及 10/20 Hz 测试均没有授权。

沿用 AUTO-DEV-001、FAST-DEV-001、CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED。无机械臂控制、上电操作、扭矩变更、回零、重放、训练、云端或 Git 写操作。
