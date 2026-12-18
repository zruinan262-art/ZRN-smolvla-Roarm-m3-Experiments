# M3S-CAM-SW-001 · RoArm-M3-S 与 CAM-001 联合软件准备

2026-12-10 至 2026-12-11（Asia/Seoul） · AUTO-DEV-001

**暂停点 `M3S-CAM-SW-001.12 / PARTIAL_ACCEPTANCE / PENDING_USER_ACTION`。**

本轮保留原始机械臂软件验收。机械臂厂商通用驱动无可验收下载，摄像头中文百度网盘补件等待提取码、公开 Docker 补件完整性失败，usbipd-win 缺失。独立摄像头工具、原始 RGB 单路数据路径和可执行离线验收已完成。

| 本轮编号 | 结果 |
|---|---|
| .1 | M3S-SW-001 原 24 件 SHA256 全部复读通过。CP210x 归档 INF 硬件 ID、架构和 Windows 签名已核对。Windows 驱动存储存在 6.7.0.0。Silicon Labs 11.6.0 HTTP 403；Microsoft 11.5.0.417 AMD64 候选的下载对话框返回 8DDD0010。Arduino IDE 2.3.10、AVR 1.8.8 保持，ESP32 3.0.7 `DEFERRED_NOT_REQUIRED`。0.84 恢复资源沿用。实机固件 `NOT_VERIFIED`。[恢复专项](M3S-SW-001-RECOVERY-001.md) |
| .2 | Yahboom 的基础、Docker、ROS、MediaPipe、机器人视觉五类公开资料已归档。60 个可用文件通过验收，另有 1 个官方 Docker 隔离样本。中文百度网盘入口要求提取码。 |
| .3 | CAM-001 商家参数已登记为 `VENDOR_SPECIFICATION / NOT_INDEPENDENTLY_VERIFIED`。[硬件档案](HARDWARE.md) |
| .4 | CAM-001 适用厂家内参 `NOT_FOUND`。厂家/型号/实机与合成夹具来源分开记录，原始 RGB 可用于第一代实验。[标定专项](CAM-CAL-SEARCH-001.md) |
| .5 | Windows Camera、Python、OpenCV、NumPy、SciPy、FFmpeg、ROS2 包、WSL 内核和 LeRobot 接口已核对。Windows 摄像头专用环境已就绪。usbipd-win `PENDING_USER_ACTION`。 |
| .6 | 7 个采集与诊断入口、共享核心和默认 640×480/20 FPS/MJPG 配置已实现。实际模式待验收。 |
| .7 | 5 个标定入口支持针孔/鱼眼及 ROS CameraInfo。棋盘格制作、人工标定 `DEFERRED_BY_USER`。 |
| .8 | USB/IP 及 Windows OpenCV 本地文件接口均完成设计。B 路径完成 Windows 至 WSL 的合成数据交换。实际模式、吞吐和延迟待设备测试。 |
| .9 | 单摄像头 LeRobot 0.6.2 数据结构完成，三帧合成 episode 写入通过。第三方双摄像头模型及权重继续沿用原结构。 |
| .10 | WSL 10/10、Windows 10/10，另通过 ROS2、LeRobot 和跨系统文件交换 3/3。总计 **23/23 次**，均为合成或离线测试。 |
| .11 | 现有 m3s 索引、硬件与实验档案已追加。F 盘保存软件备份、参数/环境表、下载清单、SHA256、日志和报告。实际容量见 `Manifests/storage.json`。 |
| .12 | 实机检查、系统驱动安装、固件更新、模型训练和 Git 写入均未执行。保留全部联测暂停点。 |

## 尚待处理

- **Silicon Labs 11.6.0**：厂商直链 HTTP 403。Microsoft 11.5.0.417 可查询，官方下载对话框未返回可验证的 CAB。是否适配本机机械臂实际 VID/PID 须现场确认。
- **Yahboom 中文百度网盘补件**：官方入口要求有效提取码，才能显示实际分享链接。来源、入口和阻塞状态已记录。
- **Yahboom Docker 补件**：官方文件长度一致，但 OCI 层摘要不匹配，且缺失索引。下载样本以 `.integrity-failed` 隔离，等待厂商提供完整副本。Docker 教程 PDF 已通过。
- **usbipd-win**：仅方案 A 所需，安装、USB 绑定和设备测试留待用户授权阶段。方案 B 已离线通过。
- **现场验收**：摄像头 VID/PID、UVC 模式、实际帧率、畸变状态和两方案延迟，机械臂实际固件、驱动绑定和停止行为。
- **标定**：厂家匹配数据未发现，人工棋盘格和标定仍为 `DEFERRED_BY_USER`。

## 保护与证据

只读核对现有 ROS2、MoveIt2、Waveshare LeRobot、π0、SmolVLA 和 Demo V1。联合验收前后 Git HEAD、已跟踪文件状态及选定基线文件 SHA256 一致，所有新代码集中在独立摄像头目录。用户既有改动和 M3S-SW-001 原始报告保持。新 Windows 依赖仅在 F 盘独立摄像头 venv，WSL 的 PDF/LeRobot 测试依赖只在临时独立环境。

保留 `DISK-CLEAN-002 / PAUSED_BY_USER`、`M3S-001.2 / WAITING_FOR_USER_HARDWARE_ACCEPTANCE / ZERO_HARDWARE_COMMANDS`、`CLOUD-PAUSE-001 / GPU_PAUSED_BY_USER`、`Demo V1 / FROZEN`、`Action Adapter / LOCKED`、`SMOL-009 / NOT_STARTED`、`CLOSE-002 / NOT_STARTED`。

[摄像头软件详档](CAM-SW-001.md) · [标定检索](CAM-CAL-SEARCH-001.md) · [机械臂恢复专项](M3S-SW-001-RECOVERY-001.md) · [工具用法](../camera/README.md)
