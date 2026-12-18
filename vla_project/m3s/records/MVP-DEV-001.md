# MVP-DEV-001 · 2026-12-18 · 5 Hz 初验准备

M1 未通过。按原始起点固定 5 秒，25 个 200 ms 时段，每段最多计一次同槽有效应答及应答后 100 ms 内的图像，至少 23 组。另核对实际频率、间隔及连续性，任何通信异常仍停止。该统计口径不改变原档案。

[历史回算](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/MVP-DEV-001/history.json)按 RX06-FIX 的前后两段分别统计，反馈 25、28 份，间隔 101.637–299.042 / 93.124–291.800 ms，均缺 3 槽，22/25。RX07-FIX-001 首查越限未启动连续段。其关口后预览于 12:31:49 KST [断流](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/rx07-fix-001-20261218T032135Z/one-connection/camera-error.json)，原因未定。

在 smolvla/static_m1/mvp_dev_001 用 python3 -B -m unittest test_mvp 检查重复、无效、缺失及边界，用 python3 -B mvp.py 复用原调度和接收模拟。[模拟](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/MVP-DEV-001/simulation.json) 25/25。旧模拟器打印的抖动沿用 100 ms，改用 200 ms 后单独调用 simulate() [复核](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/MVP-DEV-001/jitter-check.json)，平均绝对抖动 3.354 ms。仅离线，未更改实机入口，新增开口、发送均 0。

暂停 MVP_DEV_001_OFFLINE_READY_NO_REOPEN。下次先恢复相机，按新任务绑定 5 Hz 参数、界面和单次权限。需新的现场确认及实机授权才能首查并同连接短测。通过后仅准备 M2。
