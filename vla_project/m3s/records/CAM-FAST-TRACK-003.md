# CAM-FAST-TRACK-003 · CAM-DATA-001 · CAM-DATA-002

2026-12-11 Asia/Seoul · AUTO-DEV-001 + FAST-DEV-001

**暂停点 `CAM-FAST-TRACK-003 / LONG_RETEST_CANCELLED_BY_USER / REAL_RED_OCCLUSION_VERIFIED / CAM001_7_WAIT_PHYSICAL_BOARD / CAM_DATA_002_WAIT_REAL_ROBOT_CLOCK`**

## 采集和视觉

CAM-001.7 的 A4 20 mm 棋盘格和标定软件准备沿用已验收结果。正式文件为 `Calibration/CAM-001-Checkerboard-A4.pdf`。等实体板，无实机标定。

720p MJPG 使用 CAM-001 的既有 DirectShow 设备匹配及编号 JPEG 采集。首轮会话中断，随后开始独立复测。用户表示不用十分钟复测，已停止复测专用摄像头和分析进程。保留原始帧和日志。

| 采集 | F 盘编号文件 | 首末相机时间戳跨度 | 文件样本率 | 范围内序号缺口 |
|---|---:|---:|---:|---:|
| 首轮 `mjpg.Qyqpxv` | 7,785 | 389.202 s | 20.000 FPS | 0 |
| 停止的复测 `mjpg.1cEcod` | 5,656 | 282.766 s | 19.999 FPS | 0 |

编号文件统计使用 Windows 采集单调时间戳。两轮未得到完整 WSL 接收报告、端到端延迟或正式十分钟通过结论。复测期间 WSL 解码、检测及追踪的最后一个已落日志的处理检查点为 5,000 帧。证据为 `partial-transport-summary.json` 与对应会话日志。用户动作来自首轮，不再补采。

双红目标共回放 581 帧，人工抽查 30 帧、57 个可见目标。调节红色 HSV 和相对面积门限以后，漏检从 18 降到 3，误检从 13 降到 3。这些检测阈值在同一批抽查图中调整和复验。使用同一组新阈值比较两个追踪器：旧版 1 次 ID 变化，新版 0 次。右侧物体在 1620 号帧与遮挡后 1700 号帧均为 ID 2，旧版变为 ID 6。

另以 125 帧合成场景验收双目标接近和遮挡，228 个可见目标，漏检和误检均为 0，ID 变化旧版 1 次、新版 0 次。合成粘连轮廓验证在一条轮廓覆盖两个轨迹时暂不挂 ID，分开后保留两条 ID。更长时间遮挡后仅在尺度和位置接近时尝试恢复 ID。证据位于 `verification/verification.json` 与现场叠加图。

## 界面与数据

启动通过 `bash ~/roarm_ws/vla_project/m3s/camera/fast_track_003/live.sh`。保留原图、检测及 HSV 窗口，增加采样序号缺口、接收 FPS、Windows 采集 UTC 时间、F 盘空间及记录状态。P 拍照，R 开停，S 保存阈值，Q 退出。采用已采集 CAM-001 实拍包回放进行窗口操作验收，三个窗口启动，成功拍照 1 张、启停记录并保存 16 帧，全部通过完整性校验。证据为 `dashboard-test.a4viyf3i/gui-verification.json`。实时入口复用已验证的 Windows 包发布器；本次界面按键验收用回放，避免占用正在长测的摄像头。

CAM-DATA-001 为真实图像保存六位编号、源序号、Windows 采集时间、原始传输 JPEG、尺寸、长度及 SHA-256。20 张图像完整性检查通过，重复帧和单独破坏样本被拒绝。采集文件未附带机械臂状态。

CAM-DATA-002 采用显式时钟域的最近时间戳匹配，等距取较早状态。5 个合成图像事件中 3 个配对成功（+2、−5、+3 ms），2 个超出 10 ms 门限后拒配。异时钟、真假混合、乱序时间和错误自由度均拒绝；无状态时返回 `NO_STATE`。没有生成训练数据。待设备到货后验证实际状态时间戳及映射，不影响今天的图像工具。

[工具说明](../camera/fast_track_003/README.md)。实验输出均在 `F:\VLA_Resources\Camera\CAM-001\Outputs\CAM-FAST-TRACK-003`。本轮只使用 CAM-001。Demo V1、Action Adapter、GPU 和 C 盘清理仍处原有冻结、锁定或暂停状态。
