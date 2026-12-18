# M3S-SMOL-TRAIN-002.7-M1-RX05 · 上电静态观测准备 · 2026-12-17 KST

## M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001 · 2026-12-17 23:53 KST · AFTER_RX05_CLOSED_SILENT_NO_REOPEN

[准备后的单次实测](M3S-SMOL-TRAIN-002.7-M1-RX05-RUN-001.md) · 现场已确认上电，串口只读开关各 1 次，10 秒收发均为 0 B，相机归档 100 帧，未获得关节包，授权已用完。下方是此前准备阶段的原始记录。

**软件准备已验证，实机未执行。** 暂停在 `BEFORE_ONSITE_POWER_AND_COM4`。RX05 仅复用现有相机预览并读取归档，未打开或试占串口、未发送指令、未上电、未操作机械臂。未生成现场授权文件或真实观测目录。用户需要先完成现场检查，独立决定是否现场上电，确认启动稳定并另行授权串口接收。

[RX04](M3S-SMOL-TRAIN-002.7-M1-RX04.md) · [代码](../../smolvla/static_m1/rx05/) · [F 盘准备记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/prepared.json) · [离线交互演练](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/RX05-静态观测演练.html) · [界面截图](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/ui-06/desk.png)

## RX05-A · STUDY · 上电与开口是两个风险点

- 继承 RX04 的关闭凭据。断电隔离下曾收到 `Servo ID:12 status: failed.`。示例映射为 J2 肩部主动舵机。单次失败不能诊断损坏，也无法确认此前 16、17 号报警已解除。没有重复断电测试。
- [微雪开机说明](https://docs.waveshare.net/RoArm-M3/Introduction/)指出上电会自动初始化，初始位置可能已被修改。[本机示例](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/RoArm-M3_example.ino#L118)在启动时调用 moveInit、设置扭矩并处理启动任务。当前板载版本和启动配置未知。即使主机不发命令，也不能保证静止。
- [乐鑫复位说明](https://docs.espressif.com/projects/esptool/en/latest/esp32/advanced-topics/boot-mode-selection.html)及[项目原理图摘录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/static-20261217T123105Z/checks/circuit.png)提示 CP210x 驱动开口时可能改变 DTR/RTS，进而触发复位。RX04 驱动采样为 0/0，无法排除引脚瞬态、开口前和关口后的变化。现场板版次和电平未测。
- 复用 RX02 独占只读、RX03 报文过滤、RX04 立即返回与错误记录。仅允许核对过的 COM4、10C4:EA60、115200 8N1。应用不切换控制线，不清队列，不发查询或控制包，不重连。主机读取串口驱动状态不会请求舵机动作。

## RX05-B · AUTO · 接收、图像与回读

1. [时序与筛选](../../smolvla/static_m1/rx05/timeline.py)固定 CAM-001、1920×1080 MJPG、原始像素 ROI (560, 4, 1328, 1055)，保留原标定。目标 10 Hz × 10 秒，100 槽各取最接近中心的一张原始图，丢槽不填充。每帧有源序号、读取前及读回单调纳秒、UTC 纳秒。每包有接收单调纳秒、UTC 映射、原始线值、角度和缺失字段，UTC 不参与配对。
2. [接收层](../../smolvla/static_m1/rx05/receive.py)复用 T1051 的 b/s/e/t/r/g，夹爪开度只转换一次 π−g。保留 x/y/z、v/100 和扭矩开关。无真实逐轴采样证据，温度、电流、数据新鲜度及物理同步均未知。遇启动、设备告警、串口错误、异常跳变、相机停顿或取消时终止，释放句柄，保留终止原因和已接收数据。异常片段只作诊断。
3. 摄像头和串口在同一 Windows 进程使用单调时钟。每个选中图像只匹配此前最近且未用的完整包，同刻多包不配对。要求到达差 ≤50 ms，按槽中心计算陈旧上限 80 ms，标出中心偏差超过 15 ms 的图像。到达时间差不能证明曝光与各舵机对齐。物理时钟不确定度 ≤5 ms、各轴成功位、序号和采样时刻仍待实证。任何观测均无动作标签。
4. [中文观察台](../../smolvla/static_m1/rx05/dashboard.py)复用原画、ROI、六轴曲线、未标定 URDF 姿态、末端、夹爪、相机/串口速率、同步和安全显示。故障清空关节旧值，操作按钮禁用。实时值为近期包展示，严格的一对一核对以回读表为准。
5. [准备入口](../../smolvla/static_m1/rx05/powered.py)没有自动触发机制。新授权缺失时先退出，用户确认条件并单独授权后才可生成本次凭据并调用。届时校验 24 个源文件、相机工具、模型和 ROI，交接原来仅显示图像的相机会话，重开同一台相机以取得原始读帧时刻，先验证画面刷新再核对串口身份并单次只读打开。严禁沿用 RX04 的授权或预先生成凭据。原预览在此次准备期间未被切换。
6. 实测输出将独占新建 `one-passive-observation`。静态反馈、帧包、时序 CSV、异常密文、关闭凭据及校验结果保存在 F 盘。结束后由 `archive.py` 独立解码并复核，生成只读回看。无反馈时仍保存缺失状态并停下。若失败早于窗口建立，仅保存实际发生的检查和关闭记录。

## RX05-C · AUTO · 离线验证与命令

命令从 `vla_project/smolvla/static_m1/rx05` 使用 `../../env/bin/python -B`，复用隔离环境且不写字节码。未调用实机入口。

| 操作 | 证据与范围 |
| --- | --- |
| RX05-C1 · `offline.py` | [虚拟串口回放](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/offline/SYNTHETIC_TEST-urdjco8q/readback.json)及[100 槽 CSV](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/offline/SYNTHETIC_TEST-urdjco8q/timeline.csv)。用已封存的虚拟分块、URDF 合成画面演练。300 个图像时刻，100 图、100 包、100 个到达差。正确标记人为设置的 4 个偏时。物理同步验收 0 |
| RX05-C2 · `timed_test.py` | [10 秒并发演练](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/offline/SYNTHETIC_TEST-clock-9e1ztel1/result.json)。WSL 内存时钟和模拟图像事件，300 选 100，100 个到达匹配。非硬件性能 |
| RX05-C3 · `test_rx05.py` | [11 项通过](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/offline-tests.log)，包括无授权拦截、拒绝旧凭据、静默、复位、RX04 留存行和 16/17 号模拟故障、断流、越限、异常跳变、缺失与损坏拒收。所有句柄均为测试替身 |
| RX05-C4 · `node check_ui.cjs <回看目录> <检查目录>` | [6 项浏览器检查通过](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx05-20261217T143328Z/checks/ui-06/browser.json)。离线核对 ROI 内区、曲线和逐帧操作、缩放、告警清空，无外部请求。模拟页面不会操作现有相机。实机尚未启动 |
| RX05-C5 · `archive.readback` | 重新解码 100 份 JPEG 包并检查源摘要、同帧索引、角度、时间戳及 CSV。原图和虚拟反馈未跨来源混配 |

遇到浏览器临时目录在跨系统盘上造成加载超时，改用内存临时区，实验输出仍在 F 盘。修正回看画布尺寸、告警状态被清空和测试导入路径。早期错误页面已单独封存，使用文首链接。演练与每次实际采集隔离。Windows 上电联合窗口、六轴健康和实际同步均未验证。

## RX05-D · MANUAL / AUTH · 现场交接

1. 保持主电源关闭，先检查底座、紧固件、外观、线缆、适配器及接头，确认空载。防坠和承托不能卡住可能的初始化路径，不用手托。人员和物品离开扫掠、夹点和落区。确认危险区外可立即物理切断动力，并关闭其他控制及串口程序。参照[微雪注意事项](https://docs.waveshare.net/RoArm-M3/Precautions-Before-Use/)。
2. 未通过检查、不能接受自动初始化动作、无法安全停止或对历史告警有疑虑时保持断电。现场条件全部满足后由用户自行按厂商说明决定并完成上电。若出现异常运动、撞限位、异响、过热或报警，从安全位置物理停机并停止验收。关闭预览和串口不能代替物理停机。
3. 现场启动完成并稳定无异常后，请用户报告现场情况和可见供电读数，并单独明确允许承担开口复位风险、COM4 一次被动接收最多 10 秒、0 发送、结束关闭、不重连。未单独授权不能开口。
4. [厂商协议](https://docs.waveshare.net/RoArm-M3/JSON-Command-Control/)和[本机分支](/mnt/f/VLA_Resources/RoArm-M3-S/Official/firmware/RoArm-M3_example_20260701-extracted/RoArm-M3_example/uart_ctrl.h#L60)说明 `{"T":105}` 会主动请求状态，示例应答 T1051。仅作预告，未在 RX05 中实现发送。被动静默不自动查询。若以后需要，先说明次数、连接和复位风险并取得独立授权。

沿用 AUTO-DEV-001、FAST-DEV-001、CLOUD-PAUSE-001、Demo V1 FROZEN、Action Adapter LOCKED。未控制运动、回零、卸力、拖动、重放、烧录、训练、云端计算或 Git 写操作。
