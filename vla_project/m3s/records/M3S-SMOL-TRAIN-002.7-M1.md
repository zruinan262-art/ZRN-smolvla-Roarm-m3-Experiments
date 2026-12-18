# M3S-SMOL-TRAIN-002.7-M1 · 2026-12-17 KST · FAST-DEV-002

## DAY-CLOSE-20261218-001 · 2026-12-18 KST · 已收尾，停止自动推进

[收尾与下次恢复](../../daily_logs/2026-12-18.md) · `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`。本轮程序和唯一串口连接均已关闭，主电源状态未确认。下一任务 `M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001` 尚未执行。M1-C 未完成，当前不进入 M2。

## M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001 · 2026-12-18 00:33 KST · AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN

[M1-C RX06-FIX-001](M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001.md) · 54 个完整报文，首包 48.001 ms。53 个有效连续应答，47 次受发送间隔或期限保护跳过。摄像头 100/100 张，≤50 ms 主机配对 53/100。调度修正仅合成验证，等待下一次独立授权。M2 暂不放行。

## M3S-SMOL-TRAIN-002.7-M1-RX06-08 · 2026-12-18 00:11 KST · AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED

[M1-C RX06–08](M3S-SMOL-TRAIN-002.7-M1-RX06-08.md) · 首包未完成即报 CE_OVERRUN。只认可发送及关闭证据，片段角度禁止进入示教。10 Hz 连续性能、三档时差配对、实际曲线和同步回放仍未验证。不自动重开、切换频率或进入拖动示教。

## M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 2026-12-17 23:53 KST · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[M1-C 上电实测](M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · CAM-001 与 COM4 共用 10 秒窗口，图像 100/100，实测采样 9.99221 Hz，16 帧中心偏差超过 15 ms。0 B 被动接收，真实关节配对 0/100，10 Hz 六轴、20 Hz、实际同步及现场姿态显示待验证。只读接收已关闭，禁止重跑。

## M3S-SMOL-TRAIN-002.7-M1-RX05 · 2026-12-17 23:45 KST · BEFORE_ONSITE_POWER_AND_COM4

[RX05 准备记录](M3S-SMOL-TRAIN-002.7-M1-RX05.md) · 正式 ROI、主机时间戳与一对一到达差回读已就绪，演练结果不代表硬件通过。等待现场检查与独立授权，实际关节配对仍为 0。

## M3S-SMOL-TRAIN-002.7-M1-RX04 · 2026-12-17 23:31 KST · AFTER_RX04_CLOSED_NO_REOPEN

[RX04 记录](M3S-SMOL-TRAIN-002.7-M1-RX04.md) · 接收 38.294 ms 后读到 12 号反馈失败一行，10 秒未完成。COM4 已关闭，零重连、零发送。下一步先结合现场记录核对供电条件。

## M3S-SMOL-TRAIN-002.7-M1-RX03 · 2026-12-17 23:25 KST

[M1-C 第一阶段记录](M3S-SMOL-TRAIN-002.7-M1-RX03.md) · COM4 单次打开并关闭。接收开始 83.749 ms 后 CE_OVERRUN，29 B 待读，应用收到 0 B，发送 0 B，10 秒未完成。真实关节和同步未知。下一步需要新的现场授权。

## M3S-SMOL-TRAIN-002.7-M1-RESUME-001 · 2026-12-17 23:17 KST

[续验结果](M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · 正式 ROI 更新至 (560, 4, 1328, 1055)。实拍 100/100，真实关节配对 0。只读枚举 COM4 当前映射成功。等待独立现场授权，BEFORE_SERIAL_OPEN。

## 22:10 暂停记录 · 保留原始范围

第一阶段选定 **10 Hz**，周期 100 ms，20 Hz 优化暂缓。[现行配置](../../smolvla/static_m1/phase1.json) · [上一轮静态结果](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/status.json)。原相机两次各回读 50/50 帧，均未配对关节。此轮没有重采相机或启动训练。

## RX01 与 RX02 · 动力隔离下检查 COM4

**已暂停。** 22:10 用户切换到 [WSL-INTEROP-FIX-002](../../../learning_records/WSL-INTEROP-FIX-002.md)，不再接触硬件。RX01 在开口前停止，RX02 未启动，没有本轮串口实测。F 盘两个 RX 快捷入口已停用。以下是设计及核查记录。

[现场记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T130004Z/checks/onsite.json)由用户确认。主电源 OFF，Type-C 保持连接，舵机动力已隔离，机械臂有可靠支撑，当前姿态失电不会下坠。未测舵机电压。范围仅限 COM4 被动接收、关闭及一次人工选择的重连。无控制命令、查询报文、扭矩操作、初始化、重放、固件改动或 NVS 操作。

- 22:05 [RX01](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T130004Z/observations/open.json) 的 Windows 身份预检返回 `IDENTITY_MISMATCH`，未打开串口。旧判断写死安装时的设备对象名，只有汇总错误，无法单独定位当时哪项不符。
- [RX02 源码](../../smolvla/static_m1/windows_rx.py) 读取固定的原设备实例，要求当前 PnP 健康、silabser 驱动、COM4 标签、实例注册表端口、SERIALCOMM 与 [QueryDosDevice](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-querydosdevicew) 当前映射一致，逐项记录。只申请 GENERIC_READ 独占句柄，不清队列，不主动切换控制线。检查 8N1，必要时只设主机串口波特率，按 Windows 单调时钟记块长和时刻，保留启动标记及计数，未知文本不落盘。
- [复位电路](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/checks/circuit.png) 和 [供电路径](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T130004Z/checks/usb-power.png) 来自厂商通用板原理图。USB 可能维持逻辑供电。实际板版次未核定。[乐鑫说明](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)提示开口时驱动可能改变控制线。[DCB 配置](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-dcb) 与 [驱动状态](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddser/ni-ntddser-ioctl_serial_get_dtrrts) 均不能证明引脚无瞬态。开口前、关闭后的同口 UART 不可观测。缺少启动标记不能排除复位。
- 复核命令在 `vla_project/smolvla/static_m1` 目录运行。`python3 -B -m unittest -v test_rx` 仅用内存替身，禁写字节码并列出各项结果。[8 项通过](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T130639Z/checks/test.log)。`python3 -B review_rx.py` 对照启动时源码摘要、窗口、计数、身份和句柄关闭记录，读取 F 盘证据。RX02 没有实测文件，复核程序仅用 RX01 和内存样例验证。

## 六轴采集前仍需验证

[样例 0.84](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L625) 轮询 11、12、14、15、16、17 号舵机。读取失败时位置可保留旧值。T1051 不提供每轴成功位、序号或采样时刻。肩部随动 13 号需要独立核对。历史 16、17 号反馈曾失败，动力隔离下的结果无法证明恢复。

后续需要独立确认启动安全与停机、末端两轴健康、每轴成功且新鲜、同一时基配对。沿用[已有阈值](../../smolvla/offline_prep/pilot.json)，时钟不确定度 ≤5 ms、10 Hz 网格容差 15 ms、状态年龄 ≤80 ms、图像配对偏差 ≤50 ms。缺失不补帧。真实动作目标证据仍缺，Action Adapter LOCKED。计划上电须先通知用户，本轮到此为止。
