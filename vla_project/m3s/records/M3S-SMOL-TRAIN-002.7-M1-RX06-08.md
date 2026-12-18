# M3S-SMOL-TRAIN-002.7-M1-RX06-08 · 上电查询与视觉同步联合验收

2026-12-18 KST · [RX05 关闭记录](/home/robotuser/roarm_ws/vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · [程序](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_08/) · [F 盘实验目录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/) · [中文诊断](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/diagnostic.html) · [时间线截图](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/diagnostic.png) · [SHA-256 清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/SHA256SUMS)

**RX06 失败，RX07、RX08 已跳过。** COM4 唯一一次连接已经关闭。唯一查询发出后读到 256 B，驱动报告 `CE_OVERRUN`。完整应答 0 个。未形成真实配对或动作标签。暂停在 `AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED`。

## RX06-A · MANUAL / AUTH · 已完成

- 用户统一授权单次打开、指定查询最多 1 + 100 条，单次合格才连续采集。00:00:17 KST 用户选 1 确认现场已上电稳定、工作区净空、承托防坠、现场监护和物理停止条件仍有效。已说明驱动开口可能引起复位及初始化动作。用户报告的供电状态没有得到本包电压读数验证。
- [授权](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/onsite.json)绑定[软件摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/checks/prepared.json)，[开始凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/begin.json)和[开口记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/attempt.json)一致。固定 115200 8N1，独占读写，不主动切换 DTR/RTS、不清队列、不写设备配置。DTR/RTS 初始驱动报告 0/0，30 次轮询未报变化。不能据此排除电气瞬态或复位。
- 本机串口仅写 `{"T":105}` 后接协议 LF，10 B，[原样发送文件](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/tx.bin)。状态查询 1 条，运动 0 条，扭矩控制 0 条，重发与重连 0 次。未进行恢复、上电操作、回零、拖动、模型控制、训练、固件改写或 Git 写操作。

## RX06-B · AUTO · 环境与执行

2. 在 [代码目录](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_08/) 使用 `../../env/bin/python -B build_camera.py` 离线复用项目 DirectShow 采集图和本地工具链，构建独立原始 MJPG 读帧库，未安装或替换原 Windows 专用入口。CAM-001 原预览交接成功，新窗口识别 05A3:9230，1920×1080 MJPG，正式 ROI (560, 4, 1328, 1055)。[时钟](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/clock.json)取同一 Windows 进程的 QPC 回调与 monotonic_ns，映射偏移三次均为 −50 ns，测量半宽最大 550 ns。图像时刻记录的是主机回调时刻，不能当成传感器曝光时间。
3. `../../env/bin/python -B -m unittest test_trial -v` 的 [7 组替身测试](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/checks/tests-first.txt)已通过。`../../env/bin/python -B rehearse.py` 和 `node check_view.cjs <报告目录> <检查目录>` 检查 100 个虚拟时段、原图 ROI、六轴、禁用操作、播放、模拟实时界面与断流逻辑。[离线浏览器检查](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/checks/SYNTHETIC_TEST-a_ghb0kh/browser.json)仅用于软件验证，实际没有进入连续查询。
4. 以下为用过的 Windows 命令，仅供追溯，禁止重跑。固定入口 `'/mnt/f/VLA_Resources/Camera/CAM-001/Software/win-camera-env/Scripts/python.exe' -I -B -X utf8 '\\wsl.localhost\Ubuntu-22.04\home\robotuser\roarm_ws\vla_project\smolvla\static_m1\rx06_08\launch_once.py'`。参数 `-I` 隔离环境，`-B` 不写字节码，`-X utf8` 统一编码。受平台审查后获准执行，预期先启动相机、确认画面可见、核对设备和授权，再单次开口。
5. [执行逻辑](/home/robotuser/roarm_ws/vla_project/smolvla/static_m1/rx06_08/joint.py)要求 1.5 秒开口观察，首个完整有效包须符合字段、数值、供电范围 7–12.6 V、六个扭矩开关等检查。单包期限设为 250 ms。连续窗口最多 100 个时段，各 100 ms，只允许一个未完成请求，过期跳过，绝不补发。保护阈值为工程筛查，无法证明机械安全。本次未达到连续查询门槛。
6. [关闭凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/handle.json)、[完成记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/finished.json)、[原始接收摘要](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/rx-proof.json)、[中文界面记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/display.json)和[诊断指标](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/diagnostic.json)均已落盘。原始串口内容由 Windows 当前用户 DPAPI 保护。独立固定脚本 `'/mnt/f/VLA_Resources/Camera/CAM-001/Software/win-camera-env/Scripts/python.exe' -I -B -X utf8 '\\wsl.localhost\Ubuntu-22.04\home\robotuser\roarm_ws\vla_project\smolvla\static_m1\rx06_08\inspect_fragment.py'` 仅回读本次密文和摘要，未连接设备。[提取结果](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/checks/fragment.json)只保留有完整数字分隔符的白名单字段。

## RX06-C · AUTO · 故障时序与数据

| 事件 | 实测 |
|---|---|
| 开口、查询、关闭 | 00:11:09.945048、00:11:11.446356、00:11:11.502705 KST。句柄持续 1 557.662 ms |
| 写入与接收 | 相对写入调用，写入返回 +0.8446 ms。4 × 64 B 到达于 +36.4209、+41.7853、+46.4619、+53.5831 ms |
| 故障与关闭 | +54.9197 ms 报 0x0002，驱动 RX/TX 待处理均 0 B。+56.3409 ms 关闭，距检测到错误 1.4212 ms。完整响应延迟未知 |
| 包结构 | 有 T1051 前缀，19 个数值字段含类型。未收齐右括号和行终止符。缺 torswitchE/T/R/G 与 v。无完整状态、无取代值 |
| 相机与安全 | [画面变化监测](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/guard.json)共 48 次，未触发大幅变化告警。未读到启动或舵机失败文本。不能确认没有复位、过流、过温、异常运动或历史舵机故障。异常已通知用户在安全位置检查 |
| 数据完整性 | 256 B 原始片段 SHA-256 为 `132ef5b3123b39666ccdbe26ac73822041e3dc97110e0312ac431a9cade62b85`。字节保存经加密往返和独立解封核验。传输内容不完整，不能验收 |

### 仅用于诊断的片段值

| 关节 | 报文 rad | 报文 ° | 负载原始值 | 扭矩字段 |
|---|---:|---:|---:|---|
| J1 底座 | 0.032213597 | 1.8457 | −92 | 1 |
| J2 肩部 | 0.032213597 | 1.8457 | 100 | 1 |
| J3 肘部 | 1.619883712 | 92.8125 | 144 | 未知 |
| J4 腕俯仰 | 0.015339808 | 0.8789 | 56 | 未知 |
| J5 腕旋转 | −0.007669904 | −0.4395 | 36 | 未知 |
| J6 夹爪 g | 3.130854788 | 179.3848 | −20 | 未知 |

板端片段 XYZ 为 (350.9905, 11.3106, 193.8060) mm，tit 为 0.09664079 rad。沿用项目定义 π − g，夹爪开度约 0.010738 rad / 0.6152°。[片段 CSV](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/fragment-only.csv)标记为无效、无动作且训练禁用。不得认定为有效采样、连续反馈或安全证明。

## RX07 / RX08 · 已跳过

- RX07 未发查询。10 Hz 可达性、连续应答率、丢包率、P50 / P95、最大延迟、间隔抖动、静态角度波动、负载与电压变化均未测。单次错误不足以说明 10 Hz 不可行，降低到 5 Hz 也无法保证消除单包错误。
- RX08 同步保存 0 帧，0 个有效配对。10 / 25 / 50 ms 均无可用分母。主机到达差与物理时差未知。没有真实曲线或同步序列可回放。若窗口启动，按同一 100 ms 时段中完整应答后第一幅不超过 50 ms 的图像做一对一匹配，保留时段偏差，禁止填充或插值。
- [请求记录 CSV](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/joints.csv)只有一条无效请求，角度留空。[同步 JSONL](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/sync.jsonl)和[完整应答 JSONL](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/one-connection/data/T1051.jsonl)均为空。[统计](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/stats.json)未测指标为空值。[只读回看](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx06-08-20261217T145958Z/analysis-001/review.html)标识未启动。相机继续[本机预览](http://127.0.0.1:62034/)，不持续存图。示教、执行、扭矩和重放按钮禁用。
- WSL 使用 `evidence.derived` 从封存文件导出结果，`../../env/bin/python -B diagnostic.py` 独立核对软件摘要、原始时序、发送内容、授权与句柄关闭并生成诊断页。离线 Chromium 核对六轴行、8 个时刻、4 种宽度及零网络请求。

## RX06-D · STUDY / AUTH · 精确暂停点

[微软 ClearCommError 说明](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-clearcommerror)将 0x0002 归为字符缓冲区越限并有字符丢失。0x0001 才对应输入缓冲区溢出。驱动错误出现时队列为空无法证明报文完整，也无法定位损失发生在硬件、USB 或驱动哪一层。[RX03](/home/robotuser/roarm_ws/vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX03.md)也曾在被动接收时出现相同错误位。不能仅凭 256 B 推断固定上限。厂商[反馈协议](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)及[本机示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_module.h#L648)未提供逐轴成功位和采样时刻。[工作电压](https://docs.waveshare.net/RoArm-M3/Precautions-Before-Use/)与[驱动开口风险](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)继续适用。

后续先由用户在安全位置确认现场、OLED 电压及可见告警。若异常，按现场应急方案物理停机。关闭串口不能急停。本次授权已用完，不重连、不改配置、不降频补测。后续如拟进行独立单包诊断，需重新确认现场、另行授权。暂不具备拖动示教条件。沿用 AUTO-DEV-001、FAST-DEV-001、CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED。
