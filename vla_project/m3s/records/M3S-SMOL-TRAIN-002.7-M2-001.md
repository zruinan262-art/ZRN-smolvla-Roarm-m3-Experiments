# M3S-SMOL-TRAIN-002.7-M2-001 · 2026-12-18 KST · 软件准备完成，实机待确认

[待机界面](http://127.0.0.1:58192/) · [现场流程](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-001/操作说明.md) · [可见性](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-001/checks/visible.json) · [离线记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-001/checks/tmpymws03qd/1caed934fc18412881265c03cb3f512d/summary.json) · [LeRobot 观测回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-001/checks/tmpymws03qd/1caed934fc18412881265c03cb3f512d/lerobot-observation-only/verified.json)

- M2-001-A　在 smolvla/m2_001 使用 python3 -B check_routes.py 验证网页只接受同源记录操作，未放行不能开始，扭矩、运动与重放路由不可用。Windows 隔离执行 open_m2.py，复用 M1 进程 20324 的本机预览、原图和 ROI。中文界面收到浏览器可见确认。M1 预览关闭或地址变化时当前待机页会断流。
- M2-001-B　python3 -B check.py 使用 M1 封存数据，首次开发时回看模块尚未就绪导致离线导出中断，补齐后验证保存、提前停止、故障和放弃。149 张原始 JPEG、25 组配对，154 个文件摘要通过。Node 仅检查回看脚本语法和 25 组骨架与图像，无播放。feed_m2.Feed 已用归档样本验证同步显示及中止。界面不提供卸力、恢复扭矩或实机重放。
- M2-001-C　bash observations.bash 指向上述离线记录目录，原生 LeRobot v3 回读 25/25，缺省 PyAV，原始时间戳旁存，动作未标注。仅检查档案，不可训练。真实 episodes 空，串口新增开口、指令、拖动、训练均 0。
- 暂停 M2_001_STANDBY_WAIT_ONSITE_AUTH。当前进程只预览，无授权开关。待一次现场确认及独立授权；先明确空载随动承托、独立限坠、停止、卸力与扭矩恢复方案。获准后另接独立校验的动态观测源，复用 Recorder、Feed.accepted / image / failure 和 Panel，禁止以 M1 静态阈值直接启动拖动。记录按钮不触发任何扭矩操作。本轮未验证真实动态采集。
