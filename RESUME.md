# 新会话交接 · 2026-12-17 22:18 KST

## DAY-CLOSE-20261218-001 · 2026-12-18 KST · 已收尾，停止自动推进

[恢复入口](vla_project/NEXT_TASK.md) · [跨日记录](vla_project/daily_logs/2026-12-18.md) · [项目规则](AGENTS.md)

暂停点为 `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`。下一任务 `M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001` 尚未启动。CAM-001、中文服务和 COM4 均已关闭，主电源状态待用户确认。旧连接授权已用完。只读恢复，不自动执行历史命令。以下预览与设备状态均为历史记录。

## M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001 · 2026-12-18 00:33 KST · AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN

[最新交接](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001.md) · RX06 通过，RX07 未达 10 Hz，RX08 部分通过。COM4 已关，单次授权已用完。保留 CAM-001 预览，F 盘有中文报告和 100 帧只读回放。下一步仅考虑另行授权的调度复验，禁止重连、示教或运动。

## M3S-SMOL-TRAIN-002.7-M1-RX06-08 · 2026-12-18 00:11 KST · AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED

[最新交接](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-08.md) · RX06 发送 1 条 T105，字符缓冲区越限后立即关闭，无完整应答。RX07 / RX08 未执行，运动与扭矩指令均为 0。当前禁止重开串口，只有新现场确认和新授权才可开始后续单独诊断。

## M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 2026-12-17 23:53 KST · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[RX05 真实结果](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · 已上电实测，COM4 开闭各 1 次，满 10 秒，零收发。100 张图像完成回读，真实六轴及同步未验证。授权已消耗。不得再开口，主动状态查询须重新确认现场并取得单独授权。历史准备记录保留。

## M3S-SMOL-TRAIN-002.7-M1-RX05 · 2026-12-17 23:45 KST · BEFORE_ONSITE_POWER_AND_COM4

[RX05 交接](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX05.md) · 准备阶段结束。没有新的现场授权文件，真实串口开口 0 次。先确认现场条件和用户上电状态，再单独取得 COM4 单次只读授权。不得沿用历史凭据。

## M3S-SMOL-TRAIN-002.7-M1-RX04 · 2026-12-17 23:31 KST · AFTER_RX04_CLOSED_NO_REOPEN

[本次实测](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX04.md) · 单次授权用完，COM4 已关闭。收到 ID 12 反馈失败告警，真实六轴样本 0，10 秒未完成。主电源保持关闭，不自动重连，不复用授权。

## M3S-SMOL-TRAIN-002.7-M1-RX03 · 2026-12-17 23:25 KST · 最新交接

[本次实验及停点](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX03.md) · M1-C 第一阶段单次开口已用完。COM4 只读打开后遇到 CE_OVERRUN，已关闭。10 秒未完成，应用收发 0 B，禁止复用单次授权。CAM-001 上次仍在预览。下一次恢复先只读核对，不启动硬件。

## M3S-SMOL-TRAIN-002.7-M1-RESUME-001 · 2026-12-17 23:17 KST · 最新交接

[本轮验收](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · CAM-001 最后为实时预览，正式 ROI (560, 4, 1328, 1055) 已由用户确认。新会话先读 NEXT_TASK.md，勿沿用旧设备状态或重复采集。暂停点为 M1-C 开口前，真实关节 0，未授权串口、上电或运动。

## 22:18 只读交接原文

**M3S-SMOL-TRAIN-002.7-M1 保持暂停。** 这次恢复只读取项目进度。不要启动机械臂、串口、相机、ROS 驱动、SDK、配对或采集脚本，不执行上电、初始化、卸力、重放、固件或 NVS 操作。不要沿用上一会话的实机授权。

## 新会话从这里开始

在 Ubuntu 终端执行下方命令。它进入项目目录，新开 Codex 会话，将本页作为只读交接任务。无需退出或重启 WSL。

```bash
bash ~/roarm_ws/vla_project/scripts/codex_capture_session.sh --handoff
```

若已打开新的 Codex，直接发送以下内容。

> 请只读 ~/roarm_ws/RESUME.md 及其中的诊断与暂停记录，用中文简短复述当前进度和待验证项。保持 M1 暂停，不启动任何硬件，不执行测试或更改配置。

## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

用户默认值已改为 `workspace-write + on-request`。七个[固定入口](vla_project/scripts/wsl_interop/fix003/README.md)已安装，两个全新 Codex 会话分别连续调用 WIN-001 两次，4/4 返回 `WINDOWS_OK`，审批请求 0。新开 Codex 即可加载，保留 WSL。WIN-002 至 007 未做 Windows 功能实测，摄像头仅静态检查。交接只读，M1 继续暂停。见[验收、备份与恢复](learning_records/WSL-INTEROP-FIX-003.md)。

## WSL-INTEROP-FIX-002 · 历史诊断与当时待办

- 普通 Ubuntu 与 Windows 双向调用、F 盘访问已由用户确认正常。无需重复排查系统配置。
- 原会话使用 Codex CLI 0.178.0，实际策略为 `workspace-write + never`。沙箱内 `WSL_INTEROP` 有值，所指 Socket 不可见，创建 `AF_VSOCK` 返回 `EPERM`。不要固定 Socket 路径。
- [启动脚本](vla_project/scripts/codex_capture_session.sh)使用 `--no-daemon`，工作目录为 `~/roarm_ws`，请求 `workspace-write + on-request`。原配置和授权规则未改动。尚未验证新会话中能否获批执行 Windows 命令，持久授权未启用。
- **交接后待办**　用户要求继续诊断时，先查看新会话的实际权限。若允许，按需审批一次只输出 `WINDOWS_OK` 的 PowerShell 测试。不要运行任何采集程序。普通命令仍可能在沙箱内被拦截。详见 [WSL 诊断及受限授权评估](learning_records/WSL-INTEROP-FIX-002.md)。

## M1 · 尚未打开 COM4

| 项目 | 交接时状态 |
| --- | --- |
| 第一阶段 | [10 Hz，周期 100 ms](vla_project/smolvla/static_m1/phase1.json)，20 Hz 优化暂缓 |
| 既有证据 | 001 离线准备、002 模拟示教及转换已验收。CAM-001 两次 10 Hz 静态检查各回读 50/50 帧，无关节配对 |
| RX01 | 22:05 返回 `IDENTITY_MISMATCH`，本轮 COM4 打开 0 次，收发均为 0 B。未确定具体冲突项 |
| RX02 | 已改为逐项核验当前设备实例及映射，8 项离线测试通过。未启动现场测试。F 盘 `Robot_Experiments` 下两个 RX 快捷入口均停用，不运行源码或存档中的副本 |
| 未验证 | 开口是否使 ESP32 复位、DTR/RTS、启动日志、115200 8N1 稳定性、关闭与重连、J5/J6 健康、六轴逐轴新鲜度、10 Hz 真实反馈与图像同步 |
| 现场 | 上次用户报告主电源 OFF、Type-C 已接、动力已隔离、已有支撑。此为历史确认。恢复实机须获新授权并重新核实现场条件，计划上电前先通知用户 |

[实机记录与证据](vla_project/m3s/records/M3S-SMOL-TRAIN-002.7-M1.md) · [安全记录](vla_project/m3s/records/SAFETY.md) · [项目暂停点](vla_project/NEXT_TASK.md) · [离线验收](vla_project/smolvla/teach_mock/验收报告.md)

真实合格示教仍为 0 条。Action Adapter LOCKED，Demo V1 FROZEN。正式训练、云端 GPU、C 盘清理、CLOSE-002 及 ROS2 学习旧暂停点均未推进。保留 FAST-DEV-002 的简短反馈方式。

## 本地保存

`SESSION-HANDOFF-20261217-001` · 工作区 `/home/robotuser/roarm_ws` · 分支 `ros2-humble` · Git 基线 `154d50b3c7e18689b1388a54c65a18a3b4bb0258`。工作树包含未提交和未跟踪文件，Git 基线不含全部开发成果。未提交、推送或重置。保留 CP-001。

[本地开发快照](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/handoff/20261217-2218-KST/development.zip) · [校验清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/handoff/20261217-2218-KST/SHA256SUMS) · [恢复说明](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/handoff/20261217-2218-KST/README.md)。正常换会话直接使用原工作区。大体积数据、模型和环境保留原位置。
