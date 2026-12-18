# M3S-SMOL-TRAIN-002.7-M1-RX04 · M1-C 第一阶段 · 2026-12-17 KST

**单次实测已结束，10 秒验收未通过。** 本轮读取 29 字节，确认 12 号舵机反馈失败 1 次。告警触发自动停止，COM4 已关闭。本次授权已耗尽，暂停在 `AFTER_RX04_CLOSED_NO_REOPEN`。

[上轮 RX03](M3S-SMOL-TRAIN-002.7-M1-RX03.md) · [本轮 F 盘目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/) · [Windows 记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/observations/open.json) · [告警原文核对](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/checks/servo-alert.txt) · [独立回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/checks/readback.json)

## RX04-A · AUTH / MANUAL

23:27 用户选择上轮选项 1，在现场安全条件不变的前提下授权 COM4 再单次只读打开，目标 10 秒，保留异常数据，零发送。按现场条件记录主电源关闭、舵机动力隔离、Type-C 接入且有可靠承托。未独立测量电压、物理引脚或实际扭矩。[本轮授权摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/checks/onsite.json)绑定源码与 RX03 关闭记录，未复用 RX03 授权。

## RX04-B · AUTO · 实机输出

| 检查 | 结果 |
| --- | --- |
| 设备身份 | 前后各 9 项核对通过，CP210x 10C4:EA60，COM4，silabser，`\Device\Silabser2`，PnP 错误码 0 |
| 打开和关闭 | KST 23:29:40.941 至 23:29:40.984，GENERIC_READ 独占，打开 1 次、关闭 1 次、重连 0 次。单调时钟测得句柄持有 43.304 ms |
| 配置 | 115200、8N1，无软硬件流控，未重设波特率。两次驱动快照均显示 DTR、RTS 为 0，额外一次轮询未报告改变，无主动控制线切换 |
| 接收 | 24 次 ReadFile 调用，1 个非空块。接收开始后 38.294 ms 获得 29 B，1 行，无残尾。3.226 ms 后已完成关闭 |
| 结束原因 | `SERVO_COMM_FAILURE`，进程退出码 2。已有队列检查未报告 CE_OVERRUN，无隔离片段追加读取。窗口中断，没有末次驱动统计，无法确认 RX03 问题已消除 |
| 反馈及控制 | 应用发送 0 B，机械臂指令 0 条。T1051、真实六轴样本和配对均为 0。电压、电流、温度、扭矩和复位状态未知。未检测到启动标记不能排除复位 |
| 相机 | CAM-001 在同一 PID 13044 保持预览，开口前后源帧 29310 → 29491，显示确认 9309 → 9367。ROI (560, 4, 1328, 1055) 不变，无新增图像采集任务 |

[尝试凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/observations/attempt.json) · [结束凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/observations/finished.json) · [相机当前状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/current.json)

## RX04-C · STUDY · 实测与推断

完整行文本为 `Servo ID:12 status: failed.`，含 CRLF 共 29 B，SHA-256 为 `8f8c78765b3095bf668c07061a4377e8e1e3139bf240d07bc4fa73d8b58324c0`。Windows 关闭串口后用 [DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata) 保存[当前用户密文](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/observations/passive.dpapi)并在内存解密回读相符。WSL 独立核验密文摘要，并按示例的允许输出格式重组告警行，其长度与摘要均匹配全部接收数据。RX03 的未读队列碰巧也是 29 B，不能倒推上次内容。

- [厂家示例配置](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_config.h#L87)将 ID 12 定义为肩部主动舵机，ID 13 为随动舵机。[反馈处理](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L72)的读取失败分支会打印本次告警，失败时位置可能保留旧值。未核实当前板载固件与示例完全一致。
- [启动检查](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L217)和[常规轮询](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L625)都会读取 12 号。单行无法确定启动阶段。当前动力隔离可以影响反馈，无法确认故障根因、其他轴是否正常或肩部舵机是否损坏。不能推断历史 16、17 号问题已恢复。

## RX04-T · AUTO · 软件改动和复核

1. 从 `vla_project/smolvla/static_m1` 执行 `python3 -B -m unittest -v test_rx04 test_overrun_evidence`。`-B` 禁止生成缓存，`-v` 显示用例。[9 项模拟测试通过](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx-20261217T142711Z/checks/offline-tests.log)，覆盖单次锁、异常退出、短读、越限和数据隔离。
2. [RX04 入口](../../smolvla/static_m1/rx04_once.py)复用 RX02、RX03 单次逻辑和故障处理，空队列等待由 5 ms 缩至 1 ms。核对[立即返回超时](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-commtimeouts)。只有单一 CE_OVERRUN、待收大于零且待发为零时才额外提取一次不超过 4096 B 的损坏片段并停止。本次通过常规读取取得完整告警。
3. 实机执行记录为 `F:\VLA_Resources\Camera\CAM-001\Software\win-camera-env\Scripts\python.exe -I -B -X utf8 \\wsl.localhost\Ubuntu-22.04\home\robotuser\roarm_ws\vla_project\smolvla\static_m1\rx04_once.py`。`-I` 隔离环境，`-X utf8` 统一编码。目录和尝试文件已锁定，禁止重复执行。
4. `python3 -B review_rx04.py` 使用[只读复核脚本](../../smolvla/static_m1/review_rx04.py)核验时间、身份、关闭凭据、原文摘要、来源及预览状态。输出 `STOPPED_SERVO_COMM_FAILURE`，不是六轴验收通过。

## 暂停点及下一步

主电源保持关闭。无需重复同条件开口，结合现场显示和供电隔离情况判断下一项检查。若要观察带电时的舵机反馈，须先通知用户并单独明确授权、确认机械防护和物理停机。[微雪开机说明](https://docs.waveshare.net/RoArm-M3/Introduction/)提示初始化可能自行运动。新开口、上电、指令查询、卸力、运动均未获后续授权。CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED 不变。未训练，未改固件或 NVS，未执行 Git 写操作。
