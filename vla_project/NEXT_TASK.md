## M2-FAST-TRACK-015-016 / M2-016-GOAL-001 · 2026-12-19 KST

已结束。36 条示教，H5 恢复 632 个训练窗口，ABC 1977、D 699、E 577。明显释放主边 3/24。第二轮 CPU 新增 1200 步，D 最佳 800。共同五步 E 历史复评 MAE 第一轮 2.726°、第二轮最佳 2.224°，保持 0.932°。J6 平均误差下降，明显闭合命中 6/14 降至 2/14。颜色未通过，左右方向有信号，不能证明稳定选择。六任务 Bullet 动力学成功 0/21。红球左框展示第 1 次，接近但未触指。运动学对照另计，第一轮 11.27 mm 穿球，第二轮 88.81 mm，均不能视为抓取。现有结果不支持上实机。

存档 F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-016/。入口 index.html，报告 reports/report.md，三维回放在页面内，动作专家 checkpoints/step-0800，代码 vla_project/smolvla/m2_016/。旧 M2-015 诊断及 M2-012～014 均保留。

暂停点为完成第二轮离线复评和挑战归档。建议先补充 12 条同场景换指令、明显开合、遮挡少的对照示教，每任务 2 条，保留 F 布局用于未来独立评估。补采、第三轮训练和实机均未启动。Demo V1 FROZEN，Action Adapter LOCKED，CLOUD-PAUSE-001 有效。

---

## M2-008 · M2-007 DERIVED_ACTION 已完成本地 CPU 动作专家 100 步微调与独立进程回读。单轨迹留出 MAE 0.16910 → 0.15282 rad，保持原姿态基线 0.06373 rad。仅验证训练流程，未验证泛化，不接实机。归档于 `F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-002\runs\M2-008\index.html`。以下为历史。

## [M2-006-R2](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 首条真实拖动已保存，479 组观测回读通过，非无缺失，未生成动作标签。串口已关闭，不自动恢复、归位或重连。以下为历史。

## [M2-006](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 仅现场操作，核对 runs/M2-002/M2-006，禁止自动扭矩、归位及运动。以下为历史。

## [M2-005-INIT-001 / M2-005-DRAG-001](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 现场手动 Web INIT 和拖动记录已接入，现场 INIT 一次回读通过、已关闭，拖动记录未验。禁止自动发送、恢复、重连。以下为历史。

## [M2-004-UI-002 · ① 首次实机卸力成功](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 已关闭串口，不自动重连或恢复。④及拖动采集待验证。以下为历史。

## [M2-004-UI-002](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 仅现场预检、确认并点击①，禁自动执行。④禁用。实机结果须查 runs/M2-004-UI-002。以下为历史。

## [M2-004](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 单次现场卸力入口已部署，实机结果以 runs/M2-004 为准。禁止自动执行、重连、重发及恢复。以下为历史。

## [M2-UI-CONTROL-002](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · ②现场确认启动单次静态同步，③停止保存。实机采集未验证，禁止扭矩切换及拖动。以下为历史。

## [M2-UI-UNLOCK-001](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 现场审核入口已开放，扭矩联锁保留，仅相机可录制，禁止拖动。

## [M2-002-A1 审核补记](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · 第①节点人工通过，技术条件未满足，未卸力。保留整臂路线，第②节点未审核，禁止主动运动。以下为历史。

## [M2-002-A1 卸力前审核](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-002/review-01.md) · 未放行

等待实机固件、无主动定位的卸力方式、恢复行为及独立承托防坠证据。两次独立审核，用户要求连续记录至“结束示教”，旧 5 秒入口不可用于该流程。

## [M3S-SMOL-TRAIN-002.7-M2-002](m3s/records/M3S-SMOL-TRAIN-002.7-M2-002.md) · M2_002_BLOCKED_TORQUE_MOVEMENT_RISK

整臂路线，取消 J1 单独卸力。0.84 示例卸力前主动定位，恢复未排除旧目标突动。待机界面已显示，未开串口。核实实机版本、无动作卸力与恢复、断联复位、独立承托及防坠前禁止放行。以下为历史。

## [M3S-SMOL-TRAIN-002.7-M2-001](m3s/records/M3S-SMOL-TRAIN-002.7-M2-001.md) · M2_001_STANDBY_WAIT_ONSITE_AUTH

示教台待机，仅相机，记录锁定。离线检查已通过，真实拖动 0 次。下一步先确认全程防坠、停止、卸力和恢复扭矩方案，另获现场授权后才接入实机。以下为历史。

## M2-PREP-001 · 2026-12-18 · M2_PREP_001_WAIT_ONSITE_AND_NEW_AUTH

[M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001](m3s/records/M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001.md) 已通过，5.0002 Hz，25/25，最大 41.471 ms。COM4 已关闭，不得重开。中文相机预览独立保留。M2 离线软件准备和 25 组 LeRobot 观测回读通过，正式训练样本 0。等待空载现场确认和新授权，未卸力或拖动。以下为历史。

## [M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001](m3s/records/M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001.md) · CAMERA_CHANGED_USER_HOLD_BEFORE_OPEN

用户选择 3，暂不开口。相机路径已变，先核对相机和机位，等待用户解除暂停。开口及发送均 0，仅离线通过。以下为历史。

## MVP-DEV-001 · 2026-12-18 · MVP_DEV_001_OFFLINE_READY_NO_REOPEN

[5 Hz 初验准备](m3s/records/MVP-DEV-001.md)。5 秒 25 槽，≤100 ms 至少 23 组并核对实际连续性。历史两段均 22/25，仅模拟通过。COM4 已关闭，授权已用尽，CAM-001 关口后断流。下次需恢复相机并为新授权接入短测。未进入 M2。以下为历史记录。

## M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001 · 2026-12-18 12:29 KST

[最新记录](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001.md) · RX07_FIX_001_PROBE_CE_OVERRUN_CLOSED_NO_BURST_NO_REOPEN。首查越限，已关口，连续阶段未启动。相机与中文报告保留，现场状态待复核。授权已用完，禁止重开或复用启动脚本。仅建议后续离线排查，不进入 M2。以下为历史记录。

## DAY-CLOSE-20261218-001 · 2026-12-18 KST · 已收尾，停止自动推进

[跨日开发与收尾日志](daily_logs/2026-12-18.md) · [机械臂索引](m3s/records/INDEX.md) · [本轮实测](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001.md) · [软件关闭凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/DAY-CLOSE-20261218-001/closure.json)

**精确暂停点** `AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN`

**下一任务** `M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001`，未启动。

CAM-001、采集程序及中文临时服务已正常关闭，COM4 已关闭。**物理断电未经用户确认。** 本轮授权已消耗。仅凭历史记录不得启动相机、开口、发指令或操作机械臂。下次先读 [AGENTS.md](../AGENTS.md) 和上述日志，待用户明确恢复、核对当时现场安全条件及授权范围后再执行。禁止复用旧凭据或重跑 launch_once.py。

RX06 修正后 54 份完整 T1051，连续 53/53 有效。真实反馈 5.256 Hz，主机 ≤50 ms 配对 53/100。CE_OVERRUN 唯一根因未定，调度修正仅离线 10.003 Hz。正式训练样本 0 条。

### 下次恢复顺序与验收

1. 复用[调度修正](smolvla/static_m1/rx06_fix_001/schedule_candidate.py)与已有接收程序。候选当前仅允许合成模式。核对新任务接入、独立存储目录和安全限制，不沿用旧的单次开口许可。
2. 获得当次实机授权后，先检查设备身份和现场条件，再验证 10 Hz 连续反馈。核对 10 秒内 100 个时段的实际发送、有效返回、跳过原因、延迟、抖动和串口关闭凭据。出现异常立即停止，不重连、不补发。
3. 同一窗口复验 CAM-001 的 100 帧及六轴同步。保持 1920×1080 MJPG 和正式 ROI (560,4,1328,1055)。核对 10/25/50 ms 主机配对率、缺失、无重复及独立回读，另列物理同步与逐轴新鲜度的证据。
4. 验收通过后仅准备 M2 空载拖动示教。实际卸力、拖动、运动及训练需另行授权。Demo V1 冻结，Action Adapter 锁定，云端 GPU 及 C 盘清理继续暂停。

下方为历史记录，保留当时的状态及暂停点。

## M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001 · 2026-12-18 00:33 KST · AFTER_RX06_FIX_CLOSED_RX07_RATE_SHORT_RX08_53_OF_100_NO_REOPEN

[实测报告](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-FIX-FAST-TRACK-001.md) · 单开 COM4 已关闭。RX06 完整 324 B，T105 查询 1 + 53 = 54 次，未复现 CE_OVERRUN。RX07 仅 5.256 Hz，47 个计划时段未发。RX08 100 张图像，≤50 ms 配对 53 组。调度修正仅合成验证。无动作标签，不进入 M2。下次实测需新的现场确认和单次静态查询授权。此前暂停点仅供追溯。

## M3S-SMOL-TRAIN-002.7-M1-RX06-08 · 2026-12-18 00:11 KST · AFTER_RX06_CLOSED_CE_OVERRUN_RX07_RX08_NOT_STARTED

[实测记录](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX06-08.md) · 用户授权的单次连接已用完。COM4 开闭各 1 次，仅发 1 条 T105。接收 256 B 后报 CE_OVERRUN，T1051 缺尾，0 条有效状态。RX07、RX08 未启动。CAM-001 保持预览，实际同步未验证。已通知用户检查现场，不重连、不补测、不控制。此前暂停点仅供追溯。

## M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 2026-12-17 23:53 KST · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[上电实测](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · 用户确认上电稳定，COM4 一次被动接收 10 秒，已关闭，RX/TX 均 0 B。CAM-001 保存 100/100 帧，正式 ROI (560, 4, 1328, 1055)，保留预览。真实角度、频率、设备健康及同步未知，配对 0/100。单次授权已用完，停止重复接收。若需继续，先确认现场条件和开口复位风险，另获重新开口一次及仅发一次 `{"T":105}` 的明确授权。未发查询，禁止重连和控制。下方为历史暂停点。

## M3S-SMOL-TRAIN-002.7-M1-RX05 · 2026-12-17 23:45 KST · BEFORE_ONSITE_POWER_AND_COM4

[准备记录、现场检查及上电边界](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX05.md) · 10 Hz × 10 秒离线演练已通过，正式 ROI (560, 4, 1328, 1055)。RX04 已关闭，RX05 串口开口 0 次。等待用户现场检查、本人上电后确认稳定及独立串口授权。不得重复断电开口、主动查询或初始化。

## M3S-SMOL-TRAIN-002.7-M1-RX04 · 2026-12-17 23:31 KST · AFTER_RX04_CLOSED_NO_REOPEN

[RX04 最新实测](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX04.md) · 只读打开及关闭 COM4 各一次，接收 29 B，确认 ID 12 反馈失败，零发送。告警触发提前关闭，10 秒未完成。动力隔离下不能确定舵机故障或复位。保持主电源关闭，不自动重连。CAM-001 正式 ROI 不变。

## M3S-SMOL-TRAIN-002.7-M1-RX03 · 2026-12-17 23:25 KST · AFTER_RX03_CLOSED_NO_REOPEN

[最新记录](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RX03.md) · COM4 实际开闭各 1 次，零发送。接收 83.749 ms 后驱动报 CE_OVERRUN，队列 29 B 未读，10 秒未完成。复位和真实反馈未知。单次授权已用完，不能重连、查询或上电。CAM-001 保留上次确认的 ROI 和预览。下次先核对现场情况和新授权。此前各暂停点保留。

## M3S-SMOL-TRAIN-002.7-M1-RESUME-001 · 2026-12-17 23:17 KST · BEFORE_SERIAL_OPEN

[验收与下一步](m3s/records/M3S-SMOL-TRAIN-002.7-M1-RESUME-001.md) · WSL-INTEROP-FIX-003.1 七入口功能通过，当前旧会话的全程免审批未通过。CAM-AUTO-START-001 实拍 10 Hz × 10 秒 100/100，重启通过。用户已确认正式 ROI **(560, 4, 1328, 1055)**。恢复时先核对[预览状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/resume-20261217T134916Z/preview-dk_gi_n0/current.json)的新鲜度，勿重复启动或重采。

M1-A 身份已核对，端口独占状态未知。M1-B 离线通过，M1-C 未开始。等待本次现场安全确认与单次被动接收授权，COM4 未打开，主电源和扭矩未知。旧现场授权不延续。以下为历史记录。

## CODEX-CONFIG-001 / WSL-INTEROP-FIX-003 · 2026-12-17 22:45 KST

[新会话恢复](../RESUME.md)继续只读。M3S-SMOL-TRAIN-002.7-M1 保持暂停。互操作已独立验收，后续按[指定入口](scripts/wsl_interop/fix003/README.md)执行已授权的 Windows 任务。

## SESSION-HANDOFF-20261217-001 · 2026-12-17 22:18 KST

先读 [RESUME.md](../RESUME.md)，仅恢复上下文。WSL-INTEROP-FIX-002 已诊断，新会话审批路径待验证。M3S-SMOL-TRAIN-002.7-M1 继续暂停，不启动任何硬件。

## M3S-SMOL-TRAIN-002.7-M1 · 2026-12-17 22:10 KST · FAST-DEV-002 · PAUSED

[M1 被动接收](m3s/records/M3S-SMOL-TRAIN-002.7-M1.md) · 第一阶段 10 Hz，20 Hz 优化暂缓。RX01 在开口前停止，RX02 未启动。当前暂停实机，严禁自动重连或进入下一阶段。已完成 [Codex 互操作诊断](../learning_records/WSL-INTEROP-FIX-002.md)。

## M3S-SMOL-TRAIN-002.7-M1 · 2026-12-17 21:49 KST · STATIC_ONLY

Windows 直接查看本轮静态成果可在浏览器地址栏输入 `file:///F:/Robot_Experiments/M1.html`。两轮共 296 张预览及报告已嵌入，原图样例为 `F:\Robot_Experiments\M1.jpg`。查看时不运行 M1-Static.cmd。

[真实验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/验收报告.html) · [静态示教台](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/index.html) · [本轮状态](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/report/status.json) · [复位电路](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/checks/circuit.png)。用户仅授权静态通信和观测。21:40 用户报告主电源关，Type-C 已接。Windows 当前实例、服务和注册表匹配 COM4。10 Hz 回读 50/50 帧，20 Hz 回读 96/100 帧。新 Windows 入口 `F:\Robot_Experiments\M1-Static.cmd` 只枚举和采集 CAM-001，无串口打开。已独立核对两轮 296 帧。20 Hz 第二轮缺 4 个时段，硬件丢包率未知。上电前先通知用户。通用驱动板 CP2102N 的 DTR、RTS 接入复位电路，固件样例启动会自动定位。16:39 历史串口日志在发指令前就有 16 和 17 号舵机各 6 次反馈失败。未证明当前恢复。按用户要求停在开串口之前，实机六轴频率与同步未验证。以后计划上电先通知用户。计划卸力必须先通知用户并获独立授权。保留已约定的计划断电通知，开关由用户现场操作。本轮未初始化、卸力、发运动指令、拖动、重放或训练，Action Adapter LOCKED。历史暂停项延续。

## M3S-SMOL-TRAIN-002 · 2026-12-17 21:25 KST · OFFLINE_PREP

[统一验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/验收报告.html) · [电脑示教台](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/index.html) · [封存证据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/manifests/mock-20261217T113539Z/acceptance.json) · [离线入口](smolvla/teach_mock/run.sh)。优先单臂拖动，手机新增和主动重力补偿暂缓。离线观察、虚拟串口、重采与 LeRobot v3 回读通过，实机 0 次，真实可训练 0 条。停在 002.7-M1，A1 静态只读接入尚未授权。计划断电提前通知用户，由用户操作实体开关。固件样例卸力前会主动定位，须核实实物行为、承托与停机，不能以手托代替防护。A2 空载拖动、夹爪验证及受控重放分别授权。Action Adapter LOCKED，Demo V1 FROZEN，CP-001 和 M3S-PHONE-003、CLOUD-PAUSE-001、CLOSE-002、DISK-CLEAN-002 原状态保留。

## M3S-SMOL-TRAIN-001 · 2026-12-17 20:15 KST · OFFLINE_PREP

[统一验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/验收报告.html) · [中文回放](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/index.html) · [单条示教操作卡](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/操作卡.html) · [运行说明](smolvla/offline_prep/README.md)。12 月 17 日历史录制缺后半程、同步目标与下发证据，合格示范 0 条。先由现场人员复核防坠、停机、供电、各轴反馈和净空，再核实只读六轴真实目标与对时通道，两项通过后单独授权 CAPTURE 试录 1 条。未打开设备、配对、训练或用云。Action Adapter LOCKED。Demo V1 FROZEN，CLOSE-002、CLOUD-PAUSE-001、DISK-CLEAN-002 暂停点保留。

## M3S-NVS-001 · 2026-12-17 KST · 串口清除 NVS 方案已核对，未执行

用户提出通过串口发送 `{"T":604}`，关机时断开 Type-C 并重新启动。此次仅核对原厂命令和端口信息。**未打开串口、未擦除 NVS、未发运动命令，未操作电源或线缆。** [核查记录](m3s/records/M3S-NVS-001.md) · [安全状态](m3s/records/SAFETY.md)。上次实测网络可达，J5、J6 异常和失电下落仍未排除。优先落实现场防坠、断电隔离和安全检修，再由现场人员按厂商指导评估串口操作及开机条件。保持手机配对已取消、SmolVLA Action Adapter 锁定。

## M3S-PHONE-003-UNPAIR · 2026-12-17 15:59 KST · 手机和电脑的本次配对已结束

已核实 Windows 接收端退出时的清理结果，保留代码和历史记录。不要重新启动接收器、重新配对或启用手机记录器。目标限于手机与电脑的记录会话，机械臂的 Wi-Fi 和固件不变。实机运动仍暂停。[关闭与核验](m3s/records/M3S-PHONE-002.md)。

## M3S-PHONE-003 / M3S-WEB-006 · 2026-12-17 15:51 KST · 手机已配对，实机控制仍暂停

用户要求检查旧地址并重新打开手机按键看板。15:41 电脑通过 `192.0.2.113` 读到匹配的原厂首页，控制板连续六次上报相同的 ST 地址，随后电脑已断开。主动关节查询和控制命令均为 0 条。**新推送中仍然有 J5=π、J6=0 异常**。手机原网页的旧值无法单独解释此现象。不能以网络正常或配对成功为由恢复试动。先由现场合格人员处理防坠、安全停机，再检查 16、17 号舵机的逐个应答、末端供电和接头。[安全记录](m3s/records/SAFETY.md) · [实测证据](m3s/records/M3S-WEB-001.md) · [更新后的售后材料](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-006/RoArm-M3-S-service.txt)。

此前 M3S-PHONE-002 同步程序已删除。按用户新指令，重新实现独立的 M3S-PHONE-003 只读看板。15:51 Windows 接收器报告已配对，未启用手机原厂网页触摸记录，现场计数为 0。不要把配对、触摸、实机执行混为一谈。离线复现 12 键和取消事件，记录器开关前后请求相同。[配对与离线记录](m3s/records/M3S-PHONE-002.md)。本次未更改设备、Wi-Fi、相机、固件或 SmolVLA Action Adapter，继续锁定。

## M3S-WEB-005 · 2026-12-17 KST · 用户已重启，ST 关闭，实机运动仍暂停

**先处理防坠和安全停机。** 15:13 后用户报告自行重启，已停稳、人员安全、无异响，屏幕 ST 关闭，原网页有数字但按键问题未解决。电脑未重连。不要使用旧 ST 地址或将重启前读数当作当前姿态。不要通过试按、INIT、扭矩、再次重启或手扶来排查。[安全记录](m3s/records/SAFETY.md) · [微雪机器人技术支持](https://www.waveshare.net/help_center/contact.htm) · [给售后的简报](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-005/RoArm-M3-S-service.txt)。

15:05、15:11 的三份查询均在用户这次重启前。J5、J6 反馈与从开机起未取得位置的情况相符，原因未定。用户已报告重启后手机显示 R=3.14、G=0.00。原厂页面断线后可能保留旧值，采样时刻未确认。用户要求先不再追问。当前优先由现场合格人员处理防坠、安全停机与末端供电、通信检修。勿重复清 Wi-Fi 或重新启用旧脚本。SmolVLA Action Adapter 保持锁定。[分析与原始记录](m3s/records/M3S-WEB-001.md)。

## M3S-WEB-004 · 2026-12-17 15:08 KST · 已清除保存的 Wi-Fi 配置，J5 和 J6 反馈异常未排除

当前优先执行[安全处置](m3s/records/SAFETY.md)。用户 15:03 确认通电停稳、所有键松开、人员在运动范围外、能从安全位置应急断电。随后电脑读取原厂主页并查询一次，网络收发通过。手腕旋转和夹爪同时报告异常位置和扭矩状态 0，不能把它们当实测姿态。未验收运动。禁止据此发送关节、复位、开关扭矩或重启命令。此前有失电下落，请现场合格人员先处理防坠和安全隔离。SmolVLA Action Adapter 锁定。

用户选择只删除板上 Wi-Fi 配置。实机明确回报文件已不存在。没有重启或擦除 NVS。原 ST `192.0.2.113` 在清除后仍在线，仅限此次运行。以后安全开机时预计恢复默认 AP `RoArm-M3`、`http://192.168.4.1/`，尚未开机验证。电脑已关闭会话，不自动重连。[证据与回执](m3s/records/M3S-WEB-001.md) · [检修摘要](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-004/RoArm-M3-S-service.txt)。

## M3S-WEB-003 · 2026-12-17 KST · 非预期动作未排除，暂停实机运动

14:43 用户确认通电停稳、人安全。手机按键后出现不符合预期的短动作，具体键与关节不清楚。不试动、不做 INIT 或扭矩切换，不重启或悬空断电。保持人员远离扫掠与坠落范围，[现场处置](m3s/records/SAFETY.md)优先。电脑保持断开，按键同步程序已删除，SmolVLA Action Adapter 锁定。[原厂示例离线对照](m3s/records/M3S-WEB-001.md)不能确定实机原因。

14:45 用户选方案 1，手机用机械臂自带 AP 直连，入口 `http://192.168.4.1/`。[手机直连二维码](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-003/RoArm-AP-192.168.4.1.png)已核对。14:50 用户报告重启后屏幕再次显示 `192.0.2.113`，随后确认人安全、已停稳且手机已连机械臂热点。该地址按 ST 记录在[本机地址文件](config/m3s_station.txt)，不覆盖手机 AP 入口。手机页面显示结果待确认。只看反馈与警告，连通后仍暂停运动。下方是历史状态，ST 地址不用于手机直连。

## M3S-002.1-PARK-001 · 2026-12-17 KST · 关机安全未通过

**13:33 KST 用户已自行上电并用三星手机连接，电脑仅作只读采集。** 13:35 用户选择 2，报告已有能承重的独立防坠装置。其安装位置、活动间隙与回收路线尚未独立核验。 12:54 高位断电后机械臂立即下落。12:55 用户确认无人受伤、机械臂已停稳。用户指定[12:56:22 折回底座的姿态](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-PARK-001/park-reference.png)作为以后正常关机的目标。须先安全收拢，核实失电不会危险下落，才可提示正常断电。不得把旧候选的 `park`、开机中位、撤离末位或单张照片当作已验证关机位。不自动上电、重连、复位或重放。先按[安全处置](m3s/records/SAFETY.md)复核。离线与单摄工作可继续。SmolVLA Action Adapter 锁定。

**M3S-WEB-002-STA-02 · 2026-12-17 14:33 KST。** 用户报告机械臂重启后 ST 显示 `192.0.2.163`。14:50 的屏幕读数已更新为 `192.0.2.113`。旧 ST 地址二维码不再使用。

**M3S-WEB-002-STA-HTTP · 14:32 KST · 单次检查已结束。** 用户选择 1，使用新地址，从电脑 WSL 对 `http://192.0.2.3/` 尝试一次只读请求。[5.011 秒后超时](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-002/http-status-1797485550346169893.json)，未取得 HTTP 状态码，无法判断跳转原因。没有跟随跳转、重试、读取设备反馈或发控制指令。按键看板继续暂停，未改 DHCP 和设备配置。下一步仅核对手机当前 Wi‑Fi 的地址前缀与屏幕 ST。

**M3S-WEB-002 · 2026-12-17 14:24 KST · 手机页面辨认。** 用户补充看到三个键。已核实 B L、S U、G- UG 三键属于连接测试页，设计上不能驱动机械臂。旧页仍可驻留手机浏览器。原厂页 AngleCtrl 为两排各六键。只在停稳后退出测试页，按当前网络从新标签页直接访问原厂网页。无需任何书签、配对或试动。实机响应尚未验证。此前如有松手仍动等情况，单独按异常处理。[辨认与离线核查](m3s/records/M3S-WEB-001.md#m3s-web-002)。

**M3S-PHONE-002-REMOVE · 2026-12-17 14:39 KST · 已删除按键同步程序。** [清理记录与旧实验](m3s/records/M3S-PHONE-002.md)。已核实本机同步代码、电脑部署、测试页和启动器均已删除，原电脑看板 127.0.0.1:58397 拒绝连接，用户表示已在浏览器删除，随后截图显示历史记录，未确认书签及旧标签状态。原厂页、示教和反馈记录保留。手机在新标签页直接使用机械臂原厂网页。通信恢复与故障原因均未核实。不重建看板、不重连或试动。

**最后一次只读查询已结束。** 14:16:24 至 14:16:26 KST 设备反馈连续三组相同，未见过流、过温与电压告警。仅表示当时的设备状态，不证明手机页面已连通。[只读结果](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-002/status-141626612159.json)。

**此前一次联合记录已结束。** 14:00:02 至 14:01:40 KST，CAM-001 1,879 帧，97 组关节反馈，首个与最后有效样本约间隔 96.5 秒。进程退出码 143，文件已恢复，原因尚不确定。[回看实拍与关节](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-2az2lky5/review/index.html)。末值约 [10.99, 42.98, 90.97, 71.54, −16.35, 47.64]°，仅供回顾。当前设备姿态、电源和支撑状态未知。不得据此启动、重连、断电、执行 INIT 或重放。

**M3S-PHONE-001 · 用户已确认手机手动红球入筐。** 13:33:59 至 13:42:54 记录 10,382 帧、532 组反馈。电脑停采后手机继续操作，另一次 14:00:24 [实拍](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/basket.jpg) 确认红球在上方白筐。[离线按键回看](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/teaching.html) 可辨认 129 次按键，其中 37 次触点可见 ≤500 ms。前 69 次在电脑采集时间范围内。后 60 次没有同步关节与实拍，不可重建成功路径。3 段低位模型重叠待查。单路 SmolVLA 5 份真实配对诊断已完成，禁止模型动作映射。无训练、自动抓放或新增实机授权。[实机结果与证据范围](m3s/records/M3S-PHONE-001.md) · [原厂键说明](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-WEB-001/RoArm-Web-Guide.pdf)。

用户希望以后正常关机前先复位 `INIT`。已记录为待评审偏好。示例 `INIT` 会前伸，仍需先验证回收及防坠，不自动执行或提示随即断电。示例 `Torque OFF` 先动多个关节再释放，有扫碰和下落风险。不要手扶试验。

## M3S-002.1-BALL-003 · 2026-12-17 KST

CAM-001 原生 1080p，当前 Vision 选区 [416,4,1088,1055]，保留正式 ROI。实测红球直径按 37 mm，前、左边到球外皮均约 340 mm，球心约 (313.5,21.5,18.5) mm。左白筐已移至外沿前距 390、左距 150 mm，开口前后 100、左右 140 mm。复用 BALL-002 修订为 118 段 1,384 点，名义几何通过。代入实测双向偏差仍有 16 组提前碰球、8 组触桌，禁止直接下探抓取。用户实际重新上电后确认已停稳，12:16:57 三帧一致，无设备告警。J6 实到 43.86°，空载悬停已按授权发完 13 步，4、12、13 步触发停发，随后复核稳定。最后一次夹爪对准点模型估算比名义目标水平偏约 14 mm，未通过对准和下探验收。尚未抓放。已空载撤离 12 步并高位收爪 2 步，7 次触发停发后各自复核，撤离和收爪额度已用完。12:53:00 J6 停稳在 0.62°。断电后已收拢，详见上方安全记录。已用用户照片中的 19 mm 棋盘格另做一次离线核对，详见下方。Action Adapter 锁定。[现场记录](m3s/records/EXPERIMENTS.md#withdraw-001--空载撤离与高位收爪) · [尺寸和路径](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/basket-390-150) · [撤离记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/withdraw-001/summary.json)

**CAM-001.8-TABLE-001 · 照片核对。** [单张俯拍估算](/mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.8/CAM-001.8-TABLE-001/measurement.json)的候选球心约 (305.0,6.4,18.5) mm，未标定这台拍摄设备，保留尺量原值。[更新候选](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-003/photo-table-001/candidate.json) 118 段 1,370 点，按名义几何通过，代入已有偏差仍有 16/16 组提前碰球、8/16 组触桌，禁止下发。未抓放，原 BALL-002 保留。

## M3S-002.1-RESUME-002 · 2026-12-17 KST

CAM-001 1080p、Wi-Fi 已恢复，WORKSPACE-ERR-001 已关闭。Vision 本次切换到 [416,4,1088,1055]，V1.4 正式配置保留。J1、J4、J2、J3 已各完成一次空载往返。J2、J3 正向超目标，分别经停发、复核和现场授权后抬回。8 条命令已结束，反馈稳定，回程误差最高约 2.99°。旧候选加实测方向偏差后 16 组中 4 组有桌面碰撞。精确定位、实机在途制动、夹指净空和抓放尚待验收。下一步待安全断电后实测球径、球位和左框口，重算 BALL-002。重新上电须读取新起点，运动须对应授权。SmolVLA Action Adapter 锁定。[现场记录](m3s/records/EXPERIMENTS.md#m3s-0021-resume-002--2026-12-17-kst) · [LED 实拍](/mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-003/WORKSPACE-ERR-001/raw.jpg) · [分轴结果](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESUME-002/joint-summary.json)

## VLA-M3S-V1.4 · 一小时离线实验 · 2026-12-16 至 12-17 KST

**实机暂停，Action Adapter 锁定，抓球未执行。** 本轮仅离线，未连接设备、未训练、未新增运动授权。复原姿态仍参见下方 RESTORE-001，不能将断电前状态当作新起点。

[完整结果和下一步](smolvla/records/VLA-M3S-V1.4.md) · [原厂几何路径](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-BALL-002/overview.pdf) · [视觉对照](/mnt/f/VLA_Resources/SmolVLA/outputs/VLA-M3S-V1.4/vision.pdf)

M3S-002.1-BALL-002 中点路径 1,521 个采样通过假设场景检查，两个球位估计相差约 27.6 mm，套用同一中点路径均会提前接触。恢复后最少先核实直径及球心位置，校准 J1～J4、实际夹指间隙和空载悬停。未经新安全确认及授权不试动。438 次新推理表明原示范仅前视的误差明显高于双路，红球位置变化仍未跟准。优先完成原厂基线，暂不直接下发模型预测。

## M3S-002.1-RESTORE-001 · 2026-12-16 22:56 KST

实验已按用户要求暂停。用户确认清场并授权断电前复原，参照 J5-001/before.json。MoveIt 两段 159 点，另按 J6 实到角复核 J5 五点，均通过当前简化场景。原厂 T=101、spd=10、acc=1，J6 和 J5 依次各一条，均 HTTP 200、ok=1。前四轴与实验前一致，末四帧稳定，无设备告警。J5 +0.176°，J6 距闭合 0.615°，两轴分别较实验前偏差约 0.615°，未补发。[反馈记录](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-RESTORE-001)。实机控制与被动采样会话均已结束，用户自行断电，断电状态未确认。保持暂停及 Action Adapter 锁定。未完成实机抓球。下次获得恢复指示后重新确认现场及状态，参考 VLA-M3S-V1.3 和 M3S-002.1-BALL-001，不能沿用旧运动授权。

## M3S-002.1-J5-006 · 2026-12-16 22:43 KST

J5 两段空载回正已经执行，末五帧 +0.527°，未追加补偿。其余轴不变，J6 开夹约 43.86°，无告警。两段授权已用完，未抓取。下一步准备原厂红球抓取基线，需定位球心和确定直径，模型执行仍锁定。[回正记录](smolvla/records/VLA-M3S-V1.md#j5-分段回正)

## M3S-002.1-RESUME-001 · 2026-12-16 22:39 KST

已恢复原厂红球抓取基线的现场观测。六轴与暂停前一致，J5 +19.34°，J6 空载开夹约 43.86°。候选 J5 回正路径完成离线筛查，未下发。待确认分段回正及红球实际位置，SmolVLA Action Adapter 继续锁定。[恢复记录](smolvla/records/VLA-M3S-V1.md#m3s-0021-resume-001)

## 用户暂停 · 原厂红球抓取基线

`PAUSED_BY_USER / J6_EMPTY_OPEN_VERIFIED / GRASP_NOT_RUN / ACTION_ADAPTER_LOCKED`。暂停前已发送的 `M3S-002.1-J6-002` 完成，夹爪空载开口稳定为距闭合参考约 43.86°，其余五轴反馈未变，无告警。收到暂停后未发送新指令。原厂红球抓取基线尚未开始，恢复时先核对现场和球的支撑位置。[夹爪最终反馈](/mnt/f/VLA_Resources/RoArm-M3-S/Offline/M3S-002.1-J6-002/settled-summary.json)

## M3S-002.1 · 原厂 J5 单轴实机校准

`M3S-002.1-J6-001` 已完成原厂空载开夹试动。名义开夹 9.932°，实测反馈稳定开夹 9.492°，其余五轴不变、无告警。当前红球仍在桌面，尚无抓持。下一步区分原厂抓取基线和 SmolVLA 端到端验收。[J6 试动与画面](smolvla/records/VLA-M3S-V1.md#m3s-0021--j6-原厂空载开夹)

第三、四次实机 J5 分别移动 9.580°、9.492°。第四次在用户确认延伸段线缆有余量后按已审核路径发送一次，最终稳定于 +19.336°，其余五轴反馈不变、无告警。速度设定沿用 `spd=10`，第四次最大采样区间平均约 4.24°/s，峰值速度未验证。Action Adapter 仍锁定。[J5 原厂实机记录](smolvla/records/VLA-M3S-V1.md#m3s-0021--原厂-web-单轴实机验证)

原厂单轴控制以 Waveshare Web 接口独立验证，先于完整 Pro→S 映射。J5 两次实机命令均返回 HTTP 200。首次实际移动 0.176°，第二次从新起点按 0.967° 名义步长下发，实际移动 0.527°，残差 0.439°。两次其余五轴反馈不变、无告警。实机峰值速度和在途制动未测，J5 精确到位待验证。下一步优先准备空载夹爪开合校准。SmolVLA Action Adapter 仍锁定。[原厂试动和证据](smolvla/records/VLA-M3S-V1.md#m3s-0021--原厂-web-单轴实机验证)

## VLA-M3S-V1.2 · WORKSPACE-001.5 固定三维候选工作区

`CANDIDATE_ENVELOPE_AUDITED / NO_PREDICTED_TRAJECTORY_ACCEPTED / ACTION_MAPPING_LOCKED`。候选 TCP 为 X=100～450 mm、Y=±250 mm、Z=0～450 mm，所有碰撞网格最高点 ≤450 mm。现有两组预测的四种解释均被离线门控拒绝。J5 ±1° 仅通过候选离线筛查，实际低速与在途停止待验，首次实机运动须明确授权。当前图像可见红球和两框，V2 物体未齐。运动指令 0 条。[边界、现场画面与试动恢复点](smolvla/records/VLA-M3S-V1.md#vla-m3s-v12--固定三维候选工作区)

## VLA-M3S-V1.1 · WORKSPACE-001.5 与整段轨迹审核 · 2026-12-16

`SUPPORT_DATUM_CORRECTED / TRAJECTORY_AUDITED_OFFLINE / ACTION_MAPPING_LOCKED`。D7 桌板厚度 28 mm、D8 同姿态顶部净空 220 mm、D9 肩轴最新估算约 130 mm 已归档（原约 120 mm 保留历史）。固定底座坐标按官方 STL 底面对齐，不使用碰撞例外。完整审核两组 50×6 预测和两种坐标解释，另筛查 J5 ±1° 离线姿态。M3S-002.1-STATIC-001 已登记静态六轴基线。用户确认线缆有余量并授权本次 J5 校准，按条件暂停于 `M3S-002.1 / AUTHORIZATION_RECEIVED / BLOCKED_ON_VERIFIED_SINGLE_JOINT_SPEED_AND_STOP`。下一步确认实际固件的可控低速与在途目标停止路径、复核当前障碍净空。运动指令 0 条。[本轮记录](smolvla/records/VLA-M3S-V1.md#vla-m3s-v11--workspace-0015-与整段轨迹审核)

## VLA-M3S-V1 · 红球放入左侧白框 · 2026-12-16

`OFFLINE_PREDICTED / BLOCKED_PRO_TO_S_MAPPING_AND_COLLISION_REVIEW / ACTION_MAPPING_LOCKED`。Wi-Fi 六轴与 CAM-001 1080p 恢复，正式 ROI 生效，用户确认画面上方白框为目标。已归档真实原图、六轴反馈和两组 SmolVLA 离线预测。S SDK 夹爪换算改善输入尺度，Pro→S 状态与动作映射仍待验证。离线碰撞在起点检出底座／桌面接触并拒绝首段。下一步补底座与桌面及现场障碍几何、M3S-002 方向／零点／夹爪证据，复核停止和碰撞后等待低速空载试动的明确授权。运动指令 0 条。[本轮记录与 F 盘证据](smolvla/records/VLA-M3S-V1.md)

## 用户关机暂停 · RoArm-M3-S 端到端 V1

当前为 `PAUSED_BY_USER / V1_OBSERVATION_READY / ACTION_MAPPING_LOCKED`。柜内初始化正常，OLED 12.12 V，Wi-Fi 静止反馈与主机关闭会话后的锁存通过。V1 已归档一份 1080p 原图与真实六轴反馈的接口样本，恢复后先复核现场，再进行红球与左框的正式场景准备和状态／动作映射审核。[安全验收](m3s/records/ACCEPTANCE.md) · [V1 观测](smolvla/records/SMOL-M3S-PREP-001.md)

## M3S-001.2.4 · Wi-Fi 主线现场验收 · 2026-12-16

断电外观由用户确认，照片与供电铭牌核对按用户要求跳过。底座固定及物理断电可达性已获用户确认，已按用户要求使用官方模型和已归档的 590 mm 隔板高度作静态净空估算。用户确认上隔板固定。用户选择柜内验收。台面已清空并由 CAM-001 画面核对。按用户量测与归档隔板高度估算当前静态净空约 220 mm。已确认同柜内、相近起始姿态的历史开机未碰隔板。用户已确认现场上电前条件，等待用户执行上电并回报初始化与 OLED 观察。已通过的 Wi-Fi 连通和静止反馈沿用，串口补查暂缓。1080p 候选内参、精确外参和训练暂缓，端到端实验优先使用单摄像头原图，ROI 可选。[现场步骤](m3s/records/ACCEPTANCE.md#m3s-00121--wi-fi-主线现场验收第一项--断电外观检查)

## CAM-001.7-1080P-001 与 SMOL-M3S-PREP-001 · 2026-12-16

CAM-001.7-1080P-001 实拍采集和拟合完成，候选内参暂缓用于精确外参。WORKSPACE-ERR-001 为 DEFERRED，现有室内光照继续可用。当前硬件停在 `M3S-001.2 / READONLY_NETWORK_VERIFIED / PENDING_ONSITE_EVIDENCE`。先完成现场安全、安装几何和串口身份复核，再准备 M3S-002。SMOL-M3S-PREP-001 单路离线推理可运行，但现有第三方权重单路误差明显增加，模型端任务表现和动作映射待验证。[硬件验收](m3s/records/ACCEPTANCE.md) · [模型审核](smolvla/records/SMOL-M3S-PREP-001.md)

## M3S-OFFLINE-PREP-001 · 1080p 与现场安全准备 · 2026-12-16

当前为 `M3S-OFFLINE-PREP-001 / OFFLINE_VERIFIED / WAITING_FOR_LIGHTING_AND_ONSITE_SAFETY_EVIDENCE`。补光、固定机位并采集 1080p 实拍棋盘图，现场补齐 M3S-001.2 硬件与停止证据并复核桌柜模型后再进入 M3S-002。[离线结果](m3s/records/EXPERIMENTS.md#m3s-offline-prep-001--2026-12-16)

## WORKSPACE-001.4.4 · 固定 ROI · 2026-12-16

`WORKSPACE-001.4.4 / ROI_SAVED_AND_RELOAD_VERIFIED` 已归档。1080p 实时预览持续运行，正式 ROI 使用原图 XYWH [800, 4, 1088, 1055]。[操作说明](m3s/camera/fast_track_003/README.md#固定-roi)

## WORKSPACE-001.4.3 · 最大视野预览 · 2026-12-16

停在 `WORKSPACE-001.4.3 / MAX_FOV_PREVIEW_ACTIVE / PENDING_ONSITE_CONFIRMATION`。1920×1080 原图实时预览已启动，双框与中央台面同框，待用户确认计划抓取区完整边界。[视觉验收](m3s/records/ACCEPTANCE.md#workspace-00141--现场视觉验收)

## WORKSPACE-001.4.2 · 视觉环境排查 · 2026-12-16

当前停在 `WORKSPACE-001.4.2 / DIAGNOSED / WAITING_FOR_LIGHTING_AND_CAMERA_ADJUSTMENT`。原图实时预览已启动，待补光和调整 CAM-001 构图，再核对两个框口、抓取区域及物体检测。[问题记录](m3s/records/ERRORS.md#workspace-00142--2026-12-16)

## WORKSPACE-001.4.1 · 实机现场视觉 · 2026-12-16

工作台尺寸及摄像头安装已归档。暂停于 `WORKSPACE-001.4.1 / LIVE_TRANSPORT_VERIFIED / PENDING_ONSITE_VISUAL_CONFIRMATION`。下一步集中确认摄像头固定、两个白框与中央抓取区完整入镜，以及方块和小球检测。M3S-001.2 现场硬件证据仍待补齐。[视觉验收](m3s/records/ACCEPTANCE.md#workspace-00141--现场视觉验收)

## M3S-001.2 · 到货和只读通信验收 · 2026-12-16

现行暂停点为 `M3S-001.2 / READONLY_NETWORK_VERIFIED / PENDING_ONSITE_EVIDENCE`。Windows 和 WSL2 的 Ping、HTTP 200、Python 三帧实机六轴和末端反馈均已留证。下一步补录现场铭牌、供电、固定和物理断电准备，确认实机 OLED 版本，并按本阶段清单补齐 USB/串口证据。完整硬件验收后进入 WORKSPACE-001，继而进入 M3S-002。后续 ROS2、LeRobot 可直接引用状态模块采集数据。[验收记录](m3s/records/ACCEPTANCE.md) · [实机索引](m3s/records/INDEX.md) · [状态模块](m3s/readonly_state.py)

## M3S-PLAN-UPDATE-001 · RoArm-M3-S 实机路线 · 2026-12-12

计划制定时实机任务为 `M3S-001.2 / WAITING_FOR_USER_HARDWARE_ACCEPTANCE / ZERO_HARDWARE_COMMANDS`。硬件验收后推进 WORKSPACE-001 正式布置及 VLA-M3S-V1 基础方块抓放 MVP。相机沿用 CAM-001.7 内参和已验收的离线集成。[实机路线与任务状态](m3s/records/INDEX.md#m3s-plan-update-001--2026-12-12)

## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[V2 交接与 GPU 暂停](outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/11_DEMO_V2_HANDOVER.md)

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

DEMO-V1-BUGFIX-002 / PENDING_USER_ACCEPTANCE_AND_VIDEO_RECORDING

[专项报告及证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

专项开发验收通过。暂停在 DEMO-V1-BUGFIX-001 / PENDING_USER_REACCEPTANCE_AND_VIDEO_RECORDING，等待用户重新验收与录制。

[专项报告与证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-010 · FINAL-UI-LAYOUT · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

保存 RViz 最终默认比例，扩大任务树名称列，完成六行控制按钮与状态区布局。
默认左、中、右实测 420/822/540 px。保留原视觉、规划和安全逻辑。
完成三实验切换和 EXP-001 蓝球抓放冒烟，复核授权、停止、复位与 ROS 图清理。
开发验收 DEVELOPMENT_VERIFIED。精确暂停点为
PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-008–009 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

OPT-008 将 RViz 左栏由 599 px 缩到 300 px，中央场景由 633 px 增到
932 px。右侧保持 550 px，双预览保持 247 × 170。Qt 超宽内容通过滚动
视口访问，分隔条可拖动，重启恢复布局。视觉及安全授权冒烟通过。
本地版本归档范围为当前版源码、脚本、配置和本轮专属档案。
暂停点为 PENDING_USER_ACCEPTANCE，等待最终人工验收及视频录制。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。 DEVELOPMENT_VERIFIED，PENDING_USER_ACCEPTANCE。

从交付目录运行 bash start.bash，按 USER-GUIDE.md 完成 2026-12-07 后续人工验收。

[交付报告](outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

DEVELOPMENT_VERIFIED，PENDING_USER_ACCEPTANCE。七场景视觉及三项 Mock 回归完成，下一步按操作指南进行用户验收。

[本轮报告、证据和暂停点](outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

EXT-001.1–EXT-001.10 最低功能开发验收通过，EXT-001.11 已归档。当前暂停在 EXT-001.12，由用户亲自操作三个实验并录制视频。V2 实机开发继续暂缓，GPU_PAUSED_BY_USER。

[本轮报告与暂停点](outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

---

## DAY-CLOSE-20261205 · 当前记录

| 范围 | 精确暂停点 | 恢复条件 |
| --- | --- | --- |
| Demo 1 | ACC-005 | 用户完成剩余功能验收和正式录制，随后归档。 |
| Demo 2 | DEMO2-001 | 等待 Demo 1 收尾及后续恢复指令，届时先做基础复核。 |
| 云端 GPU | GPU_PAUSED_BY_USER | 重启须独立授权。云控制台和实例运行状态本轮未复核。 |

2026-12-06 由用户继续 ACC-005 及后续剩余验收，亲自完成 OBS 正式录制并确认播放，本地归档成片与验收结果。归档后按后续指令从 DEMO2-001 基础复核起步。Demo 1 功能开发、扩展和压力复验停止。FRICTION-001 和 Gazebo 物理夹持分析暂缓。

[当日归档及证据范围](daily_logs/2026-12-05.md)

---

## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。

[现行设计](demo/DECISIONS.md) · [恢复点](demo/NEXT_TASK.md)

---

## PHASE-02-RECOVERY-005 · 2026-12-02

001.5-R.10–R.15 离线技术路线评审完成。现行首次 10 mm 无支撑载荷转移仍为 **BLOCKED**；准确暂停点为 **001.5-R.15 等待用户选择并授权**。优先评估 C（独立 J6 Effort），建议项目自有单轴控制器作为实施候选，已安装 Effort GripperActionController 仅可作为将来有安全监督的空载接口对照。B（位置加接触反馈）为备用。仍保留 D01-REV-001、方案 A 平面台、SeededJTC 与原始机械、夹爪和碰撞几何。J1–J5 继续使用已验收位置轨迹基线。

本轮只做离线审查、计算和归档。未切换控制接口，未启动仿真，未执行 Effort/Velocity、V2、GPU、实机、安装、上传、官方源码修改或 Git commit/push。GPU_PAUSED_BY_USER。001.5-R.16–R.19 已制定但未授权、NOT_RUN。未进入 001.2 或 PHASE-03。

[实验与设计](demo/EXPERIMENTS.md) · [暂停点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-004 · 2026-12-02

保持 D01-REV-001、方案 A 平面台面、SeededJTC、官方原始机械结构与 0.6 rad/s J6 稳态/差分保护。001.5-R 历史分析、坐标系修正、空载对照及微量起抬证据已归档。两条空载轨迹代入原相同的手臂目标、时长与 J6 保持值均通过。空世界移去台面与球体，异常范围收敛至带球接触、桌面约束或直接位置写入的耦合，精确归因未定位。

20 mm 加深组历史预夹持的球侧固定/运动压向力约 0.02594/0.01683 N。坐标及符号统一后，两侧竖直合力 −0.00855 N，桌面 +0.10567 N。此时主要由桌面提供承载。保留 10 g 和原摩擦配置。详见新证据 LOAD_MECHANISM.md。

**BLOCKED：首次 10 mm 无支撑载荷转移。** 继续保持 GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码或结构均未在本轮授权。未进入 001.2 与 PHASE-03。

[实验与结果](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-003 · 2026-12-02 当前状态

采用 D01-REV-001 方案 A，保护 RECOVERY-002 的 SeededJTC、地面下移 2 mm、定时轨迹和逐物理步速度门控。控制器启动验收结论保留。重新计算的 30、24、20 mm 姿态均在台面通过无接触下探及 ≥1 仿真秒连续双侧接触，其中 30 mm 左右位置均有实测。球体仍由台面支持。

当前 **BLOCKED / 001.4.7 → 001.5 的首次 10 mm 悬空诊断**。首次起抬的 J6 逐物理步差分超限，均确认取消。30 mm 延长起抬至 6.7 仿真秒仍超限。无有效抬升，后续 30/50/100 mm、3 仿真秒保持、自然释放与正式验收尚未执行。没有进入 001.2 或 PHASE-03。

本轮仅本地隔离仿真，保留官方原始夹爪、运动链和碰撞几何。GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码和更换控制路线均不在本轮授权内。

[实验](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md) · [SeededJTC](demo/physics/SEEDED_JTC.md)

## PHASE-02-RECOVERY-002 · 2026-12-02 当前状态

001.4.3-R 启动与低幅轨迹恢复验收通过。项目自有 SeededJTC 在控制器激活时将最新 position state 预填到已借用的 position command，再调用原 JTC。安装的 GazeboSystem、controller_manager 和 JTC 源码及官方 RoArm-M3 结构保持。采用空世界 2 mm 地面修正，在三个独立启动各通过 ≥5 仿真秒稳态，低幅完成和取消回执通过。两种方案 A 完整平面场景均通过独立整机无目标稳态；继续使用 D01-REV-001。现场备用控制路线未启用。

整机稳态和低幅控制的通过范围由证据限定。原 0.4 秒开夹出现原生位置差分超速，两次均确认取消。按物理步差分重新计时后开展接近对照。完整抓取状态见该回合实验档。保持 GPU_PAUSED_BY_USER，未进入 001.2 或 PHASE-03。V2、云端、真实机械臂、安装、上传、Git commit/push、修改官方源码与几何均未授权。

### 物理阶段实际暂停点

001.4.3-R 控制器接管与低幅轨迹通过，001.4.3-R.7 两种方案 A 整机静止通过。后续暂停于 **001.4.7 稳定双侧夹持未通过**。30 mm 左右位置原 0.4 s 开夹均触发速度差分保护并确认取消。按 100 Hz 控制更新与 1 ms 物理步间隔重新计时后，首次 15 mm 预接近在对齐阶段碰球。提高为 35 mm 后，左右两组都完成接近和闭合，J6 约 0.8→0.46 rad、11.686 仿真秒；保持窗口双侧接触均为 0 帧，球分别横移约 11.734 mm 和 11.768 mm，CONTACT_FAIL。24 mm 左位候选完成开夹与高位对齐，下降时固定侧 link5 意外接触球，取消已确认，未闭合。20 mm 候选和摩擦/质量波动试验 NOT_RUN，先解决接近及闭合几何再做下一组。001.5 分段抬升、100 mm、3 秒保持和释放 NOT_RUN。无有效实际抬升，正式验收计数 0。未进入 001.2 或 PHASE-03。

[恢复点](demo/NEXT_TASK.md) · [故障与实验](demo/EXPERIMENTS.md)

## PHASE-02-RECOVERY-001 · 当前状态

平面工作台使用 D01-REV-001。双场景静止、桌面接触、外力脉冲后自由滚动及冷启动复位通过无臂诊断，整机动态净空待验。当前 **BLOCKED / 001.4.3-R**。历史和当前空世界均在 J6 控制器加载前出现启动超速。地面下移 2 mm 后，所采样的早期原生超速消失，控制器接管附近仍出现位置跳变。JTC 激活参考参数对照也未通过。所有试次无 Action 目标，未执行夹持、抬升、保持、释放或视觉。

本轮仅本地 V1 仿真与项目自有代码。GPU_PAUSED_BY_USER 持续有效。保持 V2、云端、实机、安装、外传、Git commit/push 与官方源码、夹爪几何修改权限边界。

[修订记录](demo/DECISIONS.md) · [试验证据](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-02 · 2026-12-01 当前状态

PHASE-02 已执行并停在 **BLOCKED · 001.4.3 启动位置控制速率**。001.1.1–001.1.4 已生成独立场景、双球和限位台，双场景无臂静止正对照通过。整机静止与动态干涉验收仍待验证。001.4.1–.2 完成原始碰撞网格和球体几何筛查；001.4.3 的全位置控制启动反馈超速，即使移除工作台和球体仍复现。已停止全部运动诊断，未发送 Action 目标。001.4.4–.7 的动态部分与 001.5.2–.7 均 NOT_RUN，001.5.1 仅完成离线受限姿态计算。未冻结验收配置，未进入 001.2 或 PHASE-03。

本轮用户授权 001.1 → 001.4 → 001.5 的本地 V1 仿真和项目自有代码。保持 GPU_PAUSED_BY_USER，V2、云连接、实机、安装、外部上传、Git commit/push 及修改官方源码/夹爪碰撞几何均未获本轮授权。所有新试验为 DIAGNOSTIC_ONLY。历史 PHASE-01 与之前授权记录保留。

[本地诊断与证据](demo/EXPERIMENTS.md) · [准确恢复点](demo/NEXT_TASK.md)

## VLA-DEMO-001 / PHASE-01 · 2026-12-01 当前状态

PROJECT-PAUSE-002 对本地 Demo V1 的开发暂停已解除。用户正式授权 V1，本轮授权执行范围为 PHASE-01 的本地只读审计及档案更新。D00–D08 已定稿，PHASE-01 已完成，当前停在 PHASE-02（限位工作台与官方夹爪真实物理抓取开发）开始前。V1 的 001.1–001.9 尚未执行；001.10–001.12 待独立授权。VLA-DEV-011 主线仍暂缓。GPU_PAUSED_BY_USER 继续有效。云控制台当前状态未复核。实机未获授权。

本轮禁止安装、启动仿真或控制、连接云端 GPU、修改官方源码、对外上传及 Git commit/push。历史暂停和授权条款见下文。

[最终决策](demo/DECISIONS.md) · [实验与复用审计](demo/EXPERIMENTS.md) · [开发暂停点](demo/NEXT_TASK.md)

以下保留历史条款与记录。

# 项目暂停点

历史结论见 [实验档案](EXPERIMENTS.md)。

VLA-002 原任务为验证 LeRobot 与 RoArm-M3-S 的兼容性及技术路线，核对官方适配、版本矩阵、独立 Python 环境、SmolVLA 输入输出和单臂优先路线。VLA-002.2 已完成源码兼容性检查，安装和运行验收转入后续阶段。

## VLA-002.2 静态兼容性记录

**VLA-003 待完成**。独立 LeRobot 环境搭建。先固定所选上游版本与 Python、成对 PyTorch wheel、数据集转换方案；独立验证解释器和 CPU/GPU，隔离 ROS2。后续才执行授权安装及离线最小样本，硬件与上传维持关闭。

## VLA-002.2-2 远程证据与历史版本核对

继续暂停 **VLA-003**。优先确认 Waveshare 独立采集环境 + HF v0.3.3 独立训练环境的路线。对照 v0.4.4 转换备选，获得确认后再安装。

## VLA-003 恢复

GH-008.6 已验证，GH-008.7 已归档。只读预检确认系统 Python 3.10.12、Waveshare main 的 HEAD 和 pyproject Blob 与 VLA-002.2 一致。下一步仍是确认 Waveshare 采集与上游 v0.3.3 训练的独立环境安装路线，再验收解释器及配套依赖。本次未开始安装。

## 历史暂停点 VLA-003.4

**待完成**。用户确认后按 ENVIRONMENT.md 的候选组合对 ENV-002、ENV-003 进行依赖解析和正式安装。验收 PyTorch/CUDA、TorchCodec 视频读回及随后本地 v2.1 小样本。未经授权不下载模型权重、不操作硬件或使用付费云端。

### 2026-11-29 拟定的恢复顺序（历史）

VLA-003.1 至 VLA-003.3 验收通过，**暂停在 VLA-003.4**。下一轮依次确认源码及解释器、准备临时构建副本、检查完整依赖解析与下载量、在明确授权后分环境安装、运行 pip check 与 CPU/CUDA/解码测试。命令见 [环境档案](ENVIRONMENT.md#vla-0034-候选安装命令)，详细清单见 [日报](daily_logs/2026-11-29.md)。

## VLA-SEL-005 原计划（历史）

下一轮先比较 Physical Intelligence 的 OpenPI 与 LeRobot 候选，核实 π0 checkpoint 格式、实际 LoRA 入口、远程动作 chunk 接口、依赖和显存，再评估本地六维样本、十二维桥接及预算。VLA-SEL-010 主模型已确认，开发框架待确定。VLA-003.4 继续暂停。见 [模型选型](MODEL_SELECTION.md)和 [DAY-01 源码证据](daily_logs/2026-11-30.md)。

## VLA-SEL-006 计划（继续待验收）

先定位并固定旧 π0 checkpoint 的迁移前 revision，对照配置、张量键与统计量；再确定 Waveshare Python/PyTorch/Transformers 依赖锁、视频编解码与 Hub 离线预检方案。验收后再决定是否分阶段恢复 VLA-003.4，首个运行节点为不接硬件的最小样本。继续 Waveshare First，OpenPI 为备用，本阶段无新 JAX 环境。LoRA 和显存预算留在 VLA-SEL-006，通信和动作时序留在 VLA-SEL-009。见 [DAY-01](daily_logs/2026-11-30.md#vla-sel-005-waveshare-first)。

## VLA-DEV-001.9 TCP 补充验收待办

下一开发暂停点为 VLA-DEV-001.9 的实际 TCP 回环验收。紧接着按 VLA-SEL-006 验收旧 π0 checkpoint、依赖及离线训练，待所需授权和环境就绪后安排 VLA-003.4。设备到货的首节点为 VLA-DEV-001.8 的只读设备发现与单臂校准，之后按 [接入手册](HARDWARE_ONBOARDING.md)进入实机调试。

## VLA-DEV-002 · DAY-01

当前暂停在 VLA-DEV-002.2 的包索引访问与依赖解析。恢复后按 002.3–002.7 完成运行及官方数据验收；补 VLA-DEV-001.9 的真实 TCP。下一目标 VLA-DEV-003 为云端真实 π0 加载和推理，须先过 checkpoint 与独立 CUDA 验收，再单独授权权重下载与租用。

## VLA-DEV-002.2 · 长期授权后复验

当前仍停在 VLA-DEV-002.2。下一步取得当前执行器的公共软件源访问或完整离线 wheelhouse，再生成真实解析报告并安装环境。补做 VLA-DEV-002.4、002.5 与独立 TCP 验收后进入 VLA-DEV-003。

## 当前暂停点 · VLA-DEV-003 开始前

VLA-DEV-002 的本地 CPU、正式 LeRobot v2.1 合成数据、固定 π0 配置和集成已验收。下次开始 VLA-DEV-003 时，在另行授权后准备独立 CUDA/BF16 环境、门控 tokenizer 缓存和固定 revision 完整权重，并核验真实键、有效训练统计量、相机与动作 schema 和模型推理。实际采集前独立验收生产时间戳路径。

## 当前暂停点 · VLA-DEV-003.7 本地准备之后

VID-007、VLA-DEV-002 本地最终验收及 002.9 已关闭。进入真实验收前，用户需分别授权固定 π0 完整权重下载和付费 GPU 规格、时限与预算。用户还需接受 PaliGemma 条款并自行使用只读 token 填充专用缓存。实际进入云端后依次执行硬件/依赖 readiness、大小与 SHA256 核验、真实键和统计绑定、strict load、单步合成 RGB 推理。只有通过后才考虑 VLA-DEV-004 中经授权的本地/云端联调。

## 当前暂停点 · VLA-DEV-003.8 下载授权之前

先获得独立授权后才执行固定单文件完整下载并核对 SHA256。003.9 待用户私有终端完成 PaliGemma 授权缓存。004.1 待确认实际 L40S 库存、报价与具体模板，再授权运行最多 4 小时及后续资源处理。004.2–004.4 尚未执行。005 现场动作在到货和单独授权以后，优先单臂单相机。

## 最新暂停点 · 003.8 已验证，003.9 门控前

AUTO 003.8 和 006 已验收。MANUAL MAN-003 在网页批准时通知，当前无需重登、重建 token 或重复申请。批准后执行 **VLA-DEV-003.9** 固定缓存下载和真实双语离线验收。AUTH 004.1 等 AutoDL 实时报价、GPU/费用/时长和传输授权，004.2 后续验证 CUDA。005 到货后按单臂手册。STUDY 区分文件完整性、严格加载及现场采集质量。

## 最新暂停点 · VLA-DEV-007 本地系统演练后

AUTO 007.1–007.9 证据见实验档案。MAN-001/002/004/005/006 已完成，用品明细留到到货。MAN-003 仍按既有证据 PENDING，本轮无新增访问检查；获批通知后运行 003.9，独立于其他工程。MANUAL 当前无需人工操作。到货后第一项为 VLA-DEV-005 的开箱固定、现场断电确认和只读设备枚举，按单臂手册；打开 SDK、标定试动另有 AUTH。首次 AutoDL 租用在 003.9、六维绑定和有效统计来源明确后核对报价/时限并授权，实际 CUDA 从 004.2 继续。STUDY 理解状态/action、chunk 索引/TTL、统计来源和媒体时轴。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）

MAN-003 已完成，VLA-DEV-003.9 已验证。下一项云端实验为 VLA-DEV-004.1（实例和费用范围确认，AutoDL 租用暂缓）；获独立授权后，实际 CUDA 验证从 VLA-DEV-004.2 开始。到货线继续 VLA-DEV-005，学习线从 VLA-L01-EXP03.1 恢复。当前无需人工操作。

VLA-L01 学习中。VLA-L01-EXP02.1–EXP02.6 由用户在独立 Ubuntu 终端验证通过。VLA-L01-EXP03.1 暂停，尚未读取 app/__init__.py。VLA-L01-EXP03.2 尚未读取 app/__main__.py。课后测试及交互实验待确认。

## VLA-L01 · Fast Track 学习归档（2026-11-30）

- VLA-L01-EXP03.1 已验证。用户独立终端读取 `app/__init__.py` 并通过。
- VLA-L01-EXP03.2 已验证。用户独立终端读取 `app/__main__.py`，共 75 行，通过。
- VLA-L01.16、VLA-L01.17.1–17.5 已讲解。
- 理论暂停于 VLA-L01.17.6，`app/__main__.py` 第 28 行 `with ExitStack() as stack:`。知识测试尚未提交成绩。本轮不续课。

## 最新工程暂停点 · VLA-DEV-008 本地准备后

- VLA-DEV-004.1 等待 AutoDL 实时规格、报价、租用期限/预算及传输授权。进入 GPU 后精确从 VLA-DEV-004.2 第 1 阶段的驱动、CUDA 与 BF16 预检开始。通过后按 [部署清单](DEPLOYMENT.md)推进。
- 六维部署等待 VLA-DEV-005 的真实标定、合格训练/验证数据及微调导出。首轮原始模型统计注入和审计入口待后续验证。原始模型只进行通用 CUDA 验收。
- MAN-007 等设备到货，从开箱固定与物理停止开始。当前无需人工操作。

## 最新云端暂停点 · VLA-DEV-004.2 第 1 阶段

截至 2026-11-30 19:56 KST，用户已验证 VLA-DEV-004.1 Vast.ai 实例 63306158 创建、基础硬件和 SSH 登录。实例 Inactive，用户选择停机保留。下一次从核对账单与累计运行时长、恢复原实例、SSH 重验开始，再建立独立 Python 3.10 venv 并检查 cu126 依赖和 BF16。执行见 [部署档案](DEPLOYMENT.md)。云端项目入口的准备方式及本地文件传输须先确认。权重、Tokenizer 与数据维持原授权门控。学习暂停点与到货线沿用。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

当前精确暂停点为 004.2.1 首次恢复前。先由用户核实累计用量与账单，确认付费启动、A 组范围、最新 GPU 和 SSH 端点。接着 004.2.2 独立 CUDA 环境。C/D 单独获准后才进入 004.2.3 strict 和五轮推理。理论 VLA-L01.17.6、实机 005 保持暂停或待执行。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2.1 · 累计授权更新（2026-11-30）

用户正式将 63306158 与 00000000 合计上限调整为累计运行 6 小时、GPU 计算费 $10、含存储流量总额 $15。本轮只可继续现有 00000000，完成后停机保留。新上限取代本轮旧 4 小时/$2/$5，旧记录保留。A–E、必要依赖与实验授权延续。禁止新增实例、充值、变更自动充值、长期套餐、销毁、越界传输、正式训练或实机。
启动/继续部署前核实两台累计时长、可用账单、现实例费率与控制台状态。允许可靠保守上界，剩余窗口取三项最紧约束，并预留 15 分钟归档停机。当前档案缺少现实例费率和累计运行证据。004.2.1 预算门控待核。复用 SSH Agent、别名、远端 A 包及历史测试，避免重复传输。

## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

按用户当轮指示跳过等待控制台数据，复用在线 00000000；6 h/$10/$15 上限未调整，实际账单未核实。FAST-001：A 解包、B 干净固定 worktree、D 校验及恢复、独立 Python 3.10.12 venv、68 B 持久化标记完成。FAST-002：固定依赖安装、pip check、CUDA 实算 14、同步后 BF16 矩阵全部 16、FFmpeg/libsvtav1、π0 导入和离线 Tokenizer 已通过。FAST-003：Windows SCP 实测约 0.368 MB/s，按采样估计尚需约 10.55 h，超过累计 6 h 上限。已停止对应 Windows SCP，保留 82378752 B 部分文件。FAST-004 未执行。FAST-005 环境证据和依赖锁回传、SHA256 校验与恢复通过，已请用户控制台 Stop 并保留磁盘，Inactive 待确认。证据见 outputs/VLA-DEV-004.2/fast-20261130/。

## VLA-DEV-004.2.3 · FAST-003B

已登记仅对实例 00000000 的固定 π0 匿名下载授权。旧 SCP 部分文件保留。本地匿名 HEAD 退出 0，302、固定 revision、大小和 LFS SHA256 一致。云端测速与下载暂待启动前控制台状态和剩余窗口确认。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/public-head.txt。roarm-sdk 在云端 π0 extra 缺失，按需安装待处理。VLA-DEV-009 外部遥操作与人工接管 DEFERRED。VLA-L01.17.6 暂停。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

现有 00000000 环境恢复通过。16 MiB 云端测速退出 0，HTTP 206、3.907 MB/s。固定权重经 SDK 匿名下载 202.44 s，69.18 MB/s，流式 SHA256 与固定哈希一致。真实 strict 一次加载 71.77 s，缺键/额外键均 0，实际共享参数一致。五轮 REAL_MODEL_INFERENCE 输出 float32 [1,50,32]、有限、各 10 次去噪。采样首轮 0.521 s、热轮中位 0.272 s。已回传并本地验证归档。证据见 vla_project/outputs/VLA-DEV-004.2/fast-003b/。停机已请求，Inactive 待确认，累计账单待核。RoArm 实机和六维验收未执行，VLA-DEV-009 DEFERRED，理论继续暂停。

## DAY-01 收尾 · CLOSE-001–006

今日停止新增实验。工程恢复点为 [DAY-02 P0 接口审核](daily_logs/2026-12-01.md)，先读源码和既有结果，随后考虑本地 MOCK。平台收尾点独立保留在 FAST-005 控制台确认 Inactive，费用待核。VLA-DEV-009 DEFERRED、VLA-L01.17.6 暂停、005 待到货。

## DAY-03 到货前准备之后

DAY-02.04 完成，DAY-03.01–.08 的离线部分完成。下一真实步骤是独立授权下的设备识别、机械臂和相机标定，随后采集并审核首批真实 episodes。统计、训练和部署绑定在真实数据到位后继续。00000000 保留运行，探针和本地隧道已退出。


## CLOUD-PAUSE-001 · 用户主动暂停 GPU

现行状态为 GPU_PAUSED_BY_USER。Vast.ai 00000000 的连续 GPU 运行授权已暂停，DAY-02 CONTINUE 及此前授权原文保留为历史。只有用户明确恢复授权后，才可连接并开展云端计算或推理。实例启动由用户按恢复安排确认。

控制台状态为 PENDING_USER_STOP。用户亲自在 Vast 控制台对 00000000 执行 Stop，保留磁盘并确认 Inactive。

VLA 主线暂停于 DAY-03 离线准备之后、首次真实设备识别、标定及采集之前。VLA-DEV-009 为 DEFERRED，VLA-DEV-010 暂停于 010.7 之前，VLA-L01 暂停于 17.6。Gazebo SW-001.6 安装由用户报告成功，SW-001.7 启动与物理仿真待验证。

保留现有 π0 权重、Tokenizer、固定 Waveshare 源码、CUDA Python venv 及持久化标记。恢复时先取得用户明确授权，确认 00000000 的控制台状态和保留磁盘，再按授权启动。随后通过原 SSH 别名核对持久化标记、资源版本及 GPU 状态，按需复用现有资源，仅对异常文件重新校验。

## VLA-DEV-011 · 精确暂停点

路线 C 停在本地接口与 Gazebo 取消验收之后。下一步由用户确认到货、固定和停止条件，依 HARDWARE_ONBOARDING 完成只读识别、独立授权下的标定及真实示教首段。真实 LeRobot 数据和训练划分的统计是正式 checkpoint 绑定的前置条件。GPU_PAUSED_BY_USER 保持有效。Gazebo 物理抓取 DEFERRED，VLA-DEV-009 的外部控制器仍 DEFERRED，VLA-DEV-010 停于 010.7 前，VLA-L01 停于 17.6。

## VLA-DEMO-001 · DEMO-D00

当前优先任务为 VLA-DEMO-001，VLA-DEV-011 暂缓。D00 已完成本地调查及八项讨论准备，暂停在 D01 用户讨论之前。DEMO-001.1–.12 尚未启动。独立规划位于 vla_project/demo/。保留 Gazebo 物理夹持失败和 GPU_PAUSED_BY_USER。V1 须先由用户独立操作并亲自录屏验收，V2 正式开发及云端计算另行授权。

## PROJECT-PAUSE-002 · 2026-12-01

- PROJECT_STATUS = PAUSED_BY_USER
- CURRENT_TASK = VLA-DEMO-001
- LAST_COMPLETED = DEMO-D00
- NEXT_TASK = DEMO-D01_DISCUSSION
- GPU_STATUS = GPU_PAUSED_BY_USER

整个嵌入式机器人及 VLA 项目暂停于 DEMO-D01 仿真场景与机械臂模型讨论之前。DEMO-001.1–001.12 均未启动，DEMO-D01–D08 的推荐方案均待用户批准。既有成果、历史实验编号及暂停记录保留。

恢复须等待用户明确要求继续。先进行 DEMO-D01 技术讨论，用户确认具体方案后再开发。保留先 V1、后 V2 的顺序。两版最终演示均由用户本人操作软件、输入自然语言指令并录屏。

## OFFICIAL-FIRST-001 · 2026-12-02 · 当前暂停点

VLA-DEMO-001 已完成一次官方 RoArm-M3 MTC Mock Pick & Place。自主设计路线按用户决定暂停，GPU_PAUSED_BY_USER。OFFICIAL-007 等待用户按[独立操作](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPRODUCE.md)验收。详见[路线决策](demo/DECISIONS.md#official-first-001--2026-12-02--官方原版优先)及[执行证据](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md)。


## OFFICIAL-007-CLOSE · 2026-12-02 · 用户独立验收

用户于 2026-12-02 明确反馈，已亲自完成官方 RoArm-M3 MTC Pick & Place，独立验收成功。OFFICIAL-007 = PASS / USER_VERIFIED。OFFICIAL-FIRST-001 = COMPLETED。验收证据为用户明确反馈。本条未登记用户独立运行的 Action 日志、截图、具体时刻或 UUID。

项目状态为 PAUSED_BY_USER，GPU 状态为 GPU_PAUSED_BY_USER。OFFICIAL-008 = CANDIDATE / NOT_RUN，是收到明确恢复指令后的候选恢复点。

[验收与复用基线](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/REPORT.md#official-007-close--2026-12-02--用户独立验收) · [OFFICIAL-008 候选计划](outputs/VLA-DEMO-001/OFFICIAL-FIRST-001/OFFICIAL-007-CLOSE/OFFICIAL-008-PLAN.md)。此前暂停点仍作为历史记录。


## OFFICIAL-008 · 2026-12-02 · 官方 mock 桌面抓放

OFFICIAL-008.1–.6 完成。台面 Z=0.15 m，圆柱初始底面 Z=0.15 m，释放后底面 Z=0.1501001573 m。首次完整执行为 SUCCEEDED / SUCCESS (1)，圆柱仍在绿色台面有效范围内。
OFFICIAL-008.7 的独立验收说明已备，等待用户操作。自动运行停止，GPU_PAUSED_BY_USER。OFFICIAL-007 仍为 PASS / USER_VERIFIED。
[运行及故障证据](outputs/VLA-DEMO-001/OFFICIAL-008/REPORT.md) · [独立验收](outputs/VLA-DEMO-001/OFFICIAL-008/REPRODUCE.md)。


## OFFICIAL-008-CLOSE · 2026-12-02 · 独立验收收尾

OFFICIAL-008 = COMPLETED，OFFICIAL-008.7 = PASS / USER_VERIFIED。用户确认 #2、#3、#6、#7、#8、#9 执行成功。已报告执行成功率 6/6，覆盖率 6/10。#1 仅为 RViz 预览疑似侵入，#4、#5、#10 未验证。

[全部解、Cost、用户观察与冻结基线](outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/USER-ACCEPTANCE.md) · [OFFICIAL-009 候选计划](outputs/VLA-DEMO-001/OFFICIAL-008-CLOSE/OFFICIAL-009-PLAN.md)。

PAUSED_BY_USER，GPU_PAUSED_BY_USER。OFFICIAL-009 = CANDIDATE / NOT_RUN，等待用户明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009 · 圆柱体与球体对照计划补充

OFFICIAL-009-A 为圆柱体主线，沿用 OFFICIAL-009.1–.7。新增 OFFICIAL-009-B.1–.7
球体对照候选，先完成 A 再执行 B，建议正式对照每组 5 次独立尝试并纳入失败样本。
OFFICIAL-008 冻结基线和历史 Gazebo 球体物理夹持失败记录保留。
[对照计划与源码核对](outputs/VLA-DEMO-001/OFFICIAL-009-AB-PLAN/PLAN.md)。

仅归档计划，OFFICIAL-009 = CANDIDATE / NOT_RUN。PAUSED_BY_USER，
GPU_PAUSED_BY_USER。等待明确授权后从 OFFICIAL-009.1 恢复。


## OFFICIAL-009-A · 2026-12-02 · 圆柱体安全路径

OFFICIAL-009.1–.6 完成。Mock 首次开发验收及三次独立复验均成功。30 mm 抬升、
放置后沿 world +Z 撤离和任务 Action 均获验证。最小非接触采样净空为 3.547 mm。
离散碰撞检查有分辨率限制，历史 #1 仍为疑似侵入，实际轨迹缺失。
[实验记录](outputs/VLA-DEMO-001/OFFICIAL-009-A/REPORT.md) · [OFFICIAL-009.7 独立验收](outputs/VLA-DEMO-001/OFFICIAL-009-A/REPRODUCE.md)。

已停止自动开发，等待用户独立验收。OFFICIAL-009-B.1–.7 保持 NOT_RUN，
GPU_PAUSED_BY_USER。OFFICIAL-008 基线和历史证据继续保留。


## OFFICIAL-009.7-PREP · 基础版用户独立验收

OFFICIAL-009.1–.6 为 COMPLETED，四轮开发验证保留。OFFICIAL-009.7 为
WAITING_USER_VERIFICATION，尚未独立运行。采用单窗口 RViz 基础版，保留
Motion Planning 与 Motion Planning Tasks。双终端命令、记录器、FK 与关停日志见
[用户教程](outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/USER-VERIFICATION.md)。新增 [OFFICIAL-009-ERR-XY-001](outputs/VLA-DEMO-001/OFFICIAL-009.7-PREP/OFFICIAL-009-ERR-XY-001.md)，四轮已报告放置
XY 误差均值 26.7745 mm，尚未解决。GPU_PAUSED_BY_USER，OFFICIAL-009-B.1–.7 NOT_RUN。


## OFFICIAL-009.7-RECOVERY-001 · OFFICIAL-009.7-ERR-001

用户现场确认 .7.1 基础版 RViz 双面板、单 MoveGroup 与三个 active 控制器。
.7.2 因用户终端缺少 rg 提前退出，原 observe.jsonl 已有完整关节反馈，未运行抓取。
冻结入口保留。追加入口使用 GNU grep，并区分匹配、无匹配与工具或文件错误。
[新验收流程](outputs/VLA-DEMO-001/OFFICIAL-009.7-RECOVERY-001/USER-VERIFICATION.md)必须使用新证据目录，原用户首次失败记录保留。

OFFICIAL-009.1–.6 COMPLETED，OFFICIAL-009.7 WAITING_USER_VERIFICATION，
OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。等待用户亲自重试。


## OFFICIAL-009-UI-001 · RoArm Task Control

本机 Mock 在同一 RViz 增加五按钮。具有独立管理器、原安全筛选和单 MoveGroup。
已验证真实 GUI 开始与停止，以及三轮服务驱动的抓放与重置。用户最新 OFFICIAL-009.7
原始程序证据通过离线复算，完整抓放视觉确认未明确反馈，历史状态不代签。
[开发与测试报告](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/REPORT.md) · [用户独立验收](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/USER-GUIDE.md)。

恢复点 OFFICIAL-009-UI-001.8，自动运行已停止，等待用户亲自操作。
OFFICIAL-009.1–.6 保持 COMPLETED，OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。


## DAY-CLOSE-20261203 · 收尾与暂停

OFFICIAL-007、008 已完成且经用户验收。OFFICIAL-009.1–.6 和 UI-001.1–.7 已完成。OFFICIAL-009.7 程序验收通过，完整抓放视觉确认待明确反馈。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261203/USER-RESUME.md)。

## OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

用户反馈原文“我已经操作完了，非常完美。”已归档。最新独立运行 `official009-ui-run-RsD3qV` 核实 Plan Task → Check Safety → Start Task 及一轮成功抓放。第二轮、执行中 Stop Task 与 Reset Scene 缺少本次独立记录。

现行暂停点为 OFFICIAL-009-UI-001.8 · **EVIDENCE_INCOMPLETE / PAUSED_BY_USER**，等待用户下一步指令。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。XY 放置偏差、异常关停、DDS 权限隔离保持 OPEN。本次确认用户 RViz2 会话仍在运行，进程由用户保留。[独立验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-CLOSE/REPORT.md)。

## OFFICIAL-009-UI-001.8-FINAL-CLOSE · 2026-12-03

用户反馈“完成了。”已保存。RsD3qV 确认五按钮、一轮完整抓放、取消及重置重试；第二次启动被取消，仍缺第二轮完整抓放。状态为 EVIDENCE_INCOMPLETE / PAUSED_BY_USER。用户会话仍运行，等待正常关闭。OFFICIAL-009-B.1–.7 NOT_RUN，GPU_PAUSED_BY_USER，UI-002 仅归档方案。[验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-001.8-FINAL-CLOSE/REPORT.md)。

## OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

用户解除圆柱完整用户验收作为球体开发前置门槛。OFFICIAL-009-UI-001.8 仍为 EVIDENCE_INCOMPLETE。B.1–.6 本机 Mock 首次及三轮开发复验通过，一次中断和全部失败证据保留。OFFICIAL-009-B.7 用户入口已准备，等待用户独立验收。正式 A/B 各五轮延期，UI-002 只保留计划，GPU_PAUSED_BY_USER。[球体开发验收](outputs/VLA-DEMO-001/OFFICIAL-009-B/REPORT.md)。

## OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

球体 OFFICIAL-009-B.7 已按 run-JU7cby 登记 COMPLETED / USER_VERIFIED。[球体验收归档](outputs/VLA-DEMO-001/OFFICIAL-009-B.7-CLOSE/REPORT.md)。圆柱 UI-001.8 仍为 EVIDENCE_INCOMPLETE。

UI-002.1–.4 完成，在独立域 96 的同一 RViz、管理器和 Mock 中通过 T01–T14 与四轮交替抓放。UI-002.5 已准备统一入口，当前暂停等待用户独立验收。正式 A/B 延期，GPU_PAUSED_BY_USER。保留 XY 偏差、Reset 偶发超时、关停异常与 DDS 权限问题。[统一实验归档](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/REPORT.md)。

HUM-030.1–.5 为理论初步学习，HUM-030.6–.10 后续。[学习与实现依据](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/HUM-030.md)。

## OFFICIAL-010-FAST-TRACK-001 · 2026-12-04

OFFICIAL-009-UI-002.5 = USER_ACCEPTANCE_SKIPPED_BY_USER，UI-002.1–.4
和 T01–T14 开发证据保留。[用户授权记录](outputs/VLA-DEMO-001/OFFICIAL-009-UI-002.5-SKIP/REPORT.md)。

OFFICIAL-010.1–.7 本机 Mock 开发验证完成。Scene 01/02 双物体共存，T01–T12
通过，四轮指定目标抓放与两个连续顺序均已用运行反馈与 CDR 核实。离线非目标碰撞
负例被拒绝，执行期间选择锁定，Stop 后恢复两物体。当前停在 OFFICIAL-010.7，
等待用户下一步指令。正式 A/B 延期，GPU_PAUSED_BY_USER，未进入 OFFICIAL-011。
[实验记录](outputs/VLA-DEMO-001/OFFICIAL-010/REPORT.md)。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。下次仅在用户明确恢复后进入 OFFICIAL-011，继续使用已知场景数据。[收尾总览](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-011-FAST-TRACK-001 · 2026-12-04 · 本机 Mock 已恢复

用户明确要求继续机械臂实验。从 DAY-CLOSE-20261204 的 OFFICIAL-010.7
COMPLETED / DEVELOPMENT_VERIFIED 恢复。历史暂停记录保留，当前仅 OFFICIAL-011
本机 Mock 开发与验证进入进行中。GPU_PAUSED_BY_USER 继续有效。
实验路径为 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/`。

## OFFICIAL-011.7 · 2026-12-04 · 已暂停

OFFICIAL-011.1–.7 COMPLETED / DEVELOPMENT_VERIFIED。独立 ROS 域 98 的本机
Mock 通过双语正例 16、拒绝用例 20、专项控制检查 6 与完整抓放 8 次。
证据为 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/run-8f6gkz/`。
八轮通过各自反馈、动作与轨迹审计。MoveGroup/RViz 关停异常与 XY 等遗留项仍开放。
现行暂停点 OFFICIAL-011.7，PAUSED_BY_USER / GPU_PAUSED_BY_USER，等待用户下一步指令。

## OFFICIAL-012-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-011.7 恢复，前一阶段用户独立界面验收仍未执行。采用独立透视软件渲染
和 OpenCV 二维检测。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
V01–V14 通过，最终证据为
`vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-BIFYRb/`。
178 张评分图像、316 次匹配、零漏检、零误检。首轮证据不齐与关停异常已归档。
本轮无运动、实机、Gazebo 或云端 GPU。现停在 OFFICIAL-012.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER，OFFICIAL-013 未启动。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## OFFICIAL-014-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-013.8 恢复。OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
合成视觉引导本机 Mock 完成十次指定抓放和 S01–S18；第一、第二连续顺序、独立新位置、
量化误差和安全拒绝记录见 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/REPORT.md`。
分批证据、失败和修复记录悉数保留。视觉释放位置使用实际附着变换与具时序的反馈 FK。
最终 ROS 域 101 清空，关停异常及历史用户验收缺项保留。项目暂停于 OFFICIAL-014.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER。DEMO-V1 仅准备计划，未开始最终验收或 π0 推理。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。


## DEMO-V1-STABILITY-001 · 2026-12-04

从 OFFICIAL-014.8 和下午收尾恢复本机合成视觉 Mock。放置根因、变换和
历史逐轮证据已复算。六组配对开发用例平均放置 XY 从 17.147195 mm 降至
0.167193 mm，最大降至 0.231939 mm。S01–S18 通过，附着 Reset 最终单次输入恢复 READY。
正式同会话 T01–T07 通过，T08 在重新感知处以 STALE_VISION 拒绝，无运动。
T09–T20 NOT_RUN。五次冷启动均 READY，MoveGroup 与 RViz 关停异常保留。
停在 DEMO-V1-STABILITY-001.7 BLOCKED / STALE_VISION_BEFORE_MOTION。
GPU_PAUSED_BY_USER，FRICTION-001 和 Gazebo 暂缓，用户验收状态保留。
证据位于 `vla_project/outputs/VLA-DEMO-001/DEMO-V1-STABILITY-001/`。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

下一步建议 CLOSE-002 英文技术报告，再做 CLOSE-003 / REVIEW-001～008 代码复盘；均未启动。真实机械臂验收和 VLA 数据采集须另开后续任务。当前无需人工操作。
