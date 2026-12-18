# M3S-SMOL-TRAIN-002.7-M1-RX03 · M1-C 第一阶段 · 2026-12-17 KST

**10 秒测试未完成。COM4 已关闭，单次授权已用完。** 暂停点为 `AFTER_RX03_CLOSED_NO_REOPEN`。没有重连、上电、主动查询、初始化、扭矩操作、运动、固件操作或训练。本轮由 Windows 报告通信错误。无法判断控制板是否复位，也没有足够证据判断六轴或舵机健康。

[上轮暂停点](M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · [F 盘目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/) · [Windows 原始记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/observations/open.json) · [WSL 独立回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/checks/readback.json)

## RX03-A · AUTH 与 MANUAL · 已确认

23:20 用户确认此前的现场安全清单，并授权 COM4 单次被动接收 10 秒，0 发送，结束关闭，CAM-001 保持预览。主电源关闭、舵机动力隔离、Type-C 连接、支撑和防坠、净空及物理停止条件按用户现场确认记录，没有独立电气测量。[授权摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/checks/onsite.json)绑定接收代码、解析器与配置摘要。未沿用 RX01 的授权。

## RX03-B · AUTO · 开口和关闭已验证，接收提前停止

| 事件 | 实测 |
| --- | --- |
| 身份核对 | 开口前和关闭后均通过九项核对。CP210x 10C4:EA60，COM4，silabser，`\Device\Silabser2`，PnP 错误 0 |
| 开口 | 23:23:03.860 KST 成功，GENERIC_READ 独占只读 1 次，115200、8N1，未更改波特率，硬件及软件流控关闭 |
| 控制线 | 打开后、接收前驱动均报告 DTR=0、RTS=0，另一次轮询未见变化。程序未切换控制线，瞬态和引脚实际状态未知 |
| 接收 | 初始收发队列均为 0。15 次读取均返回空。接收开始后 83.749 ms，驱动报告 CE_OVERRUN，错误位 0x0002，RX 待取 29 B，TX 待发 0 B |
| 关闭 | 报错后 1.663 ms 完成关闭。23:23:03.947 KST 关闭成功，句柄持有 86.964 ms，重连 0 次，Windows 程序以状态 STOPPED 和退出码 2 结束 |
| 反馈证据 | 应用接收 0 B、发送 0 B，机械臂指令 0 条。无可解码启动行、T1051、六轴样本或配对。无完整驱动计数增量。复位、供电电压、过流、温度、扭矩与舵机通信告警均未知 |
| 实时预览 | 同一 Windows PID 13044，开口前后相机读帧序号 17481 → 17662，显示确认 5543 → 5601。正式 ROI (560, 4, 1328, 1055)，未另存画面。相机心跳只统计相机进程，不代表整个项目串口计数 |

[开口前身份](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/observations/preflight.json) · [单次尝试凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/observations/attempt.json) · [结束凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142042Z/observations/finished.json) · [相机实时状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/current.json)

## RX03-C · STUDY · 错误定位

[ClearCommError 文档](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-clearcommerror)将 0x0002 定义为字符缓冲区越限并发生字符丢失。[COMSTAT 文档](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-comstat)中的 cbInQue 是待读字节数。此次 29 B 为当时队列深度，实际丢失数量和这 29 B 的内容未知。原程序的通用错误名 COM_ERROR_OR_TX_PENDING 覆盖了多种情况，本次明确由错误位触发，发送队列为零。

[RX02 的 queues 与 listen](../../smolvla/static_m1/windows_rx.py#L285) 在 ReadFile 前检查错误，第 333 行检查抛出异常，第 334 行的下一次读取没有执行，随后进入 finally 关闭句柄。该顺序说明应用没有拿到当时的待取数据。无法从现有文件恢复这段内容，也无法定位错误是由驱动、链路、设备启动或其他因素引起。[乐鑫说明](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)提到打开串口时驱动可能改变控制线，本轮的有限采样无法排除复位。

## RX03-DIAG · AUTO · 离线验证

- 基于[新单次接收入口](../../smolvla/static_m1/rx03_once.py)和原 RX02 实现。保留 [RX03 测试](../../smolvla/static_m1/test_rx03.py)和[独立回读代码](../../smolvla/static_m1/review_rx03.py)。F 盘目录和尝试文件均为排他创建，当前目录已封存。不得复用本次脚本重新尝试。
- 用[离线替身](../../smolvla/static_m1/test_overrun_evidence.py)模拟 15 次空读后出现同样的错误位和队列深度，复现了故障前检查导致应用未取得数据的现象。模拟字节均为合成输入，未用于解释真实启动内容。
- [故障片段处理](../../smolvla/static_m1/overrun_evidence.py)只接受回调，没有开口入口。未来单独授权后，可在已验证[立即返回的读取方式](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commtimeouts)下，针对单一 CE_OVERRUN、TX 队列为 0 且 RX 待取时，最多额外读一次已排队片段，限 4096 B。仅记录摘要及允许的标记，保留原错误、停止和关闭行为，损坏片段不能计作有效六轴。仅离线验证，未接入本次实机，未证明溢出根因已消除。

## 命令与结果

1. **RX03-T1** 在 `vla_project/smolvla/static_m1` 用 `python3 -B -m unittest -v test_rx` 和 `python3 -B -m unittest -v test_rx03` 运行模拟测试。`-B` 禁止生成字节码，`-v` 列出结果。分别 8/8、4/4 通过，覆盖独占只读、单次限制、复位、告警和异常关闭。
2. **RX03-H1** 已执行的 Windows 命令为 `F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe -I -B -X utf8 \\wsl.localhost\Ubuntu-22.04\home\robotuser\roarm_ws\vla_project\smolvla\static_m1\rx03_once.py`。`-I` 隔离环境，`-X utf8` 固定编码。平台审批只涉及此次固定脚本，不能替代现场授权。真实接收窗口提前终止，未补测。
3. **RX03-T2** 在同目录用 `python3 -B review_rx03.py` 回读 F 盘凭据、源码摘要、时间顺序、错误、关闭及预览，核验结果 STOPPED_CE_OVERRUN。`python3 -B -m unittest -v test_overrun_evidence` 离线验证错误顺序、读取上限和敏感信息过滤，3/3 通过。

## 下一步 · 未授权

保持主电源关闭，不以接通主电源排查此故障。再次打开串口需要用户重新确认当时的现场条件并另行授权一次。授权前仅允许离线分析。若现场曾显示重启、异响、意外动作或其他异常，先记录并保持暂停。上电前须提前通知用户并等待独立授权。CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED 延续。
