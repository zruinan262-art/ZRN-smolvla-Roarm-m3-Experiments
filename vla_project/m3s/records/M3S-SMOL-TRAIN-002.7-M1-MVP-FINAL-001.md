## M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001 · M1 已通过 / M2-PREP-001 离线准备完成

2026-12-18 12:45 KST。用户确认主动换相机 USB 接口且要求继续，覆盖下方旧暂停。仅本轮绑定新 DirectShow 摘要，保留既有入口和历史记录。CAM-001 1920×1080 MJPG，ROI (560,4,1328,1055)，CP210x COM4 10C4:EA60。现场授权已用完，串口已关，预览独立保留。

- 01 在 smolvla/static_m1/mvp_final_001 用 python3 -B build_camera_mvp.py 复用原编译程序绑定新端口。Windows 隔离执行 start_mvp.py，单次开闭，T105 首查 1 条加连续 25 条。驱动越限、损坏、跳过、运动、扭矩操作、重发及重连均 0。连续段 12.11–12.12 V，六轴扭矩字段全 1，无设备告警。
- 02 python3 -B results.py 导出后用 python3 -B verify_mvp.py 逐项回读。5 秒 5.0002 Hz，间隔 188.302–214.213 ms。149 张原图，25 张选帧和 ROI 均已核验。≤10/25/50/100 ms 配对分别 9/18/25/25，最大 41.471 ms。主机到达差，不证明物理同步和逐轴新鲜度。仅本轮静态验收通过，历史越限根因未定。
- 03 bash prep.bash 复用 LeRobot v3 工具验证 25 组 RGB 与六轴输入，逐帧一致，实际时戳另存。仅 REAL_STATIC_OBSERVATION，无动作标签，不可训练。中文示教台已实测。只读三维文件的脚本语法及 25 组骨架结构已检查，未播放。
- 04 M2_PREP_001_WAIT_ONSITE_AND_NEW_AUTH。首次空载观察拟 5 秒，起止各留 1 秒。先核实随动承托、独立防坠、线缆与侧板净空、停止条件和现场监护。J6 独立保持未证实。未开启拖动或卸力，不能以 M1 静态程序直接执行 M2，动态工况及卸力方式须另行确认。

[统计](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/analysis-001/stats.json) · [独立核验](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/analysis-001/independent.json) · [采集记录](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/analysis-001/sync.jsonl) · [软件准备](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/M2-PREP-001/plan.json) · [观测回读](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/M2-PREP-001/verified.json) · [清单](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/SHA256SUMS)

### 以下为历史

# M3S-SMOL-TRAIN-002.7-M1-MVP-FINAL-001 · 2026-12-18 KST

暂停点 CAMERA_CHANGED_USER_HOLD_BEFORE_OPEN。用户选择 3，相机或机位变化，暂不开口。禁止自动绑定新路径、采集或启动串口，未生成实机凭据。M1 待验，未进入 M2。

1. Windows 隔离运行 metadata.py [只读枚举](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/checks/changed.json)。COM4 CP210x 10C4:EA60 实例匹配。唯一 05A3:9230 的 DirectShow 路径摘要由 11f07053… 变为 0883a3cb…，早期校验 CAMERA 拒绝。未启动预览。串口开口 0，发送 0。
2. smolvla/static_m1/mvp_final_001 中 python3 -B offline.py [模拟](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/static/mvp-final-001-20261218T033807Z/checks/simulation.json) 验证 5 秒 25 槽、首查在内最多 26 次、100 ms 边界与中文界面模板。5.00016 Hz，25/25。未执行实机采集或回放。
3. 先恢复原相机和机位，或确认新配置并核对 1920×1080 MJPG、ROI (560,4,1328,1055) 的实际覆盖。用户明确解除暂停后方可接入实机入口并重新核对现场和设备。

### MVP-FINAL-001-USB-01 · 只读补充

用户确认两台设备仍接扩展坞。Windows Get-PnpDevice -PresentOnly 与 Get-PnpDeviceProperty 查询 LocationPaths，均 OK，共享 PCIROOT(0)#PCI(1400)#USBROOT(0)#USB(1)，05A3:9230 相机下接 USB(1)#USBMI(0)，10C4:EA60 COM4 下接 USB(3)。无旧拓扑对照，未证明路径变化原因或机位。未打开设备，保持用户暂停。
