# M3S-SMOL-TRAIN-002.7-M1-RX07-FIX-001 · 2026-12-18 12:25 KST

**未通过，已关闭 COM4。** RX07_FIX_001_PROBE_CE_OVERRUN_CLOSED_NO_BURST_NO_REOPEN。本轮单次授权用完，禁止复用或重开。用户确认现场已上电、初始化完成且姿态稳定。关口不代表断电或机械制动。已通知用户检查现场，故障后的物理状态未确认。

[中文事件回看](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/analysis-001/report.html) · [统计](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/analysis-001/stats.json) · [独立核验](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/analysis-001/independent.json) · [串口凭据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/one-connection/handle.json) · [校验清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/SHA256SUMS)

- 01 环境。WIN-002、004、005 分别枚举串口、确认 F 盘约 427.4 GiB 可用并启动原图窗口。Windows 隔离 Python -I -B -X utf8 运行 metadata.py，只读确认唯一 COM4，10C4:EA60 CP210x，实例匹配，签名驱动 11.5.0.417。联合入口复查设备，DirectShow 1920×1080 MJPG，ROI (560,4,1328,1055)。保留[中文预览](http://127.0.0.1:59191/)与 Chrome 报告。预览为临时服务，连续 600 秒无客户端会退出。
- 02 准备。在 smolvla/static_m1/rx07_fix_001 使用 python3 -B offline.py 验证拒绝路径、六种模拟故障及修正调度。合成 100/100、10.00341 Hz。setup07.py 将原接收、候选等待和本轮路径绑定。按用户本次授权生成新计划与单次凭据。
- 03 实测。Windows 隔离入口 start07.py 调用 capture07.py，仅一次打开和关闭。115200 8N1，DTR/RTS 报告 0/0。只发 T105 加 LF 一次，运动、扭矩控制、重发、重连均 0。21.1521 ms 收首字节，45.1674 ms 读后锁存 0x0002，3.5977 ms 后关口。累计 overrun 增量 0 与即时错误位不一致，按越限失败。驱动 RX 323 B，读取 321 B，交付 320 B，隔离末 1 B，队列余 2 B 未读。无 LF，片段无效。关口时间 12:25:49.085 KST。
- 04 分析。依次用 python3 -B 执行 export07.py、diagnose.py、replay_fault.py 导出 CSV/JSONL，检查凭据、原图及时间线，并按实测分块合成注错，异常拒收、正常通过。Node 验证事件切换。首查有效 0/1，连续计划未启动，10/25/50 ms 比率、六轴、电压、连续延迟、抖动及频率均未测。仅 1 张未配对前置图，无同步或三维样本。上轮 5.256 Hz、53/100 仍为历史结果。REAL_STATIC_OBSERVATION，训练样本 0。
- 05 后续。先离线对比失败与成功的接收时序、驱动错误位和计数器。根因未定。任何实测需新现场确认及授权。M2 不放行，Action Adapter LOCKED，Demo V1 FROZEN，云端暂停。
