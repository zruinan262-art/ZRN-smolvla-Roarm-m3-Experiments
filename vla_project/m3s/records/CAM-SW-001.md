# CAM-SW-001 · CAM-001 软件准备

2026-12-10 至 2026-12-11（Asia/Seoul） · 原 CAM-SW-001.1–.8 和 REV-001，纳入 M3S-CAM-SW-001。摄像头标称参数见 [硬件档案](HARDWARE.md)，CAM-001.1–.9 沿用历史编号。

## 官方资料

F 盘目录为 `F:\VLA_Resources\Camera\CAM-001\`，与 WSL `/mnt/f/VLA_Resources/Camera/CAM-001/` 对应。Yahboom 官方 USB-Camera 仓库固定在 `f94594b01a29296a36164873849219c4a50f7c65`，57 个 Blob 均按 Git Blob SHA-1 验证内容，再计算本地 SHA256。

| 资料编号 | 已归档官方仓库文件 | 内容 |
|---|---:|---|
| CAM-DOC-001 | 4 | 参数、设备识别和显示，另有官方 Drive 的 Windows PE32 预览工具。 |
| CAM-DOC-002 | 7 | Docker 基础、镜像、设备和教学容器使用，另有 Drive 公开 ROS Melodic docker-save 包，归档完整性验收失败。 |
| CAM-DOC-003 | 32 | ROS1 摄像头预览、ROS/OpenCV、视觉追踪、几何、目标检测和 RGB/HLS/HSV 颜色滤波。 |
| CAM-DOC-004 | 10 | MediaPipe 身体、手部、面部和手势案例。 |
| CAM-DOC-005 | 1 | 机器人视觉颜色循迹。 |
| 入口与索引 | 3 | README、附件入口、产品图，另有两个课程入口 HTML 快照。 |

官方前端根据脚本加载课程目录。旧站的中文百度网盘按钮 `material=634, cid=url1` 在同一页面要求提取码，提交有效码后站点才返回最终链接。其直接网盘分享地址无法从已授权公开页面确认，状态为 **BLOCKED_DOWNLOAD / PENDING_USER_ACTION**。已归档 60 个通过下载验收的公开文件（31,633,037 字节）。另保存 1 个到达官方标称长度但 OCI 内部验证失败的镜像（4,760,421,888 字节），标记 `FAILED_ARCHIVE_INTEGRITY` 并以 `.integrity-failed` 后缀隔离。官方分段响应在归档缺失索引的区段和本地同为零字节；详见 `Reports/docker-range-probes.log`。[中文课程入口](https://admin.yahboom.com/study_module/USB-camera) · [用户指定入口](https://www.yahboom.com/study_module/USB-camera) · [固定提交](https://github.com/YahboomTechnology/USB-Camera/tree/f94594b01a29296a36164873849219c4a50f7c65) · [官方附件目录](https://drive.google.com/drive/folders/14iV67kzz2fgPnfam2__X7e8RmyMq-bYW)

## 软件环境

| 平台 | 已验收的软件与依赖 |
|---|---|
| Windows 11 26H2 x64 build 26300 | Windows Camera 2026.2610.4.0，系统 Python 3.14.8、NumPy 2.5.4。系统 Python 未检出 OpenCV、SciPy、PyYAML。 |
| 独立 Windows 环境 | `Software/win-camera-env` 内 Python 3.14.8，OpenCV 4.13.0.92、NumPy 2.5.4、PyYAML 6.0.4。依赖仅安装在新环境。 |
| WSL2 | 系统 Python 3.10.12，OpenCV 4.5.4、NumPy 1.21.5、SciPy 1.8.0、PyYAML 5.4.1、FFmpeg 4.4.2。OpenCV 负责采集、转换、校正和视频读写，SciPy 与独立 FFmpeg CLI 无需用于日常工具运行。 |
| ROS2 Humble | image_tools 0.20.10、cv_bridge 3.2.1、camera_calibration_parsers 3.1.13。未检出完整 camera_calibration、usb_cam、v4l2_camera、v4l-utils。本轮未安装 ROS 包。 |
| LeRobot | Waveshare 0.1.0 与 SmolVLA LeRobot 0.6.2 环境原样保留。分离的临时 Python venv 只读引用既有 LeRobot 0.6.2 代码，并自带 datasets 4.8.5、pandas 2.3.3 和 PyAV 15.1.0。 |
| USB/IP | WSL 内核 6.18.58.1，配置含 USB/IP core/VHCI、UVC 和 Video4Linux 模块，模块文件存在。检查时没有 `/dev/video*`，Windows 未检出 usbipd 命令或服务，标记 **PENDING_USER_ACTION**。 |

## 采集与校正工具

`../camera/` 下有七个摄像头入口 **camera_check.py、camera_preview.py、camera_capture.py、camera_fps_test.py、camera_stability_test.py、camera_config.py、camera_timestamp_check.py**，五个标定入口 **load_camera_calibration.py、validate_camera_calibration.py、convert_camera_info.py、undistort_preview.py、calibration_report.py**，以及本地文件帧传输和独立数据接口组件。采集设置与返回值分开记录，RGB 由已解码 BGR 帧转换。录制采用 MJPG AVI，单帧采用 PNG。窗口预览需要桌面，使用 `--headless` 可纯解码检查。默认请求 640×480 / 20 FPS / MJPG，设备能力待实测。时间戳记录来源，丢帧为间隔估算，源读取失败会返回明确错误并释放资源。工具默认要求显式源类型，`--video` 仅接受普通视频文件。

标定工具支持 OpenCV 针孔/鱼眼和 ROS CameraInfo、YAML/JSON，记录来源、证据等级和文件 SHA256。工具拒绝尺寸不符、缺字段、非有限值、矩阵结构错误和未经确认的裁剪或 binning。缺少参数返回 `CALIBRATION_NOT_AVAILABLE`。原棋盘格制作与人工内参标定保持 **DEFERRED_BY_USER**。[使用说明](../camera/README.md) · [厂家内参检索](CAM-CAL-SEARCH-001.md)

## 接入候选与单摄像头

| 指标 | A · USB/IP → WSL V4L2 | B · Windows OpenCV → WSL 共享目录 |
|---|---|---|
| 延迟 | 路径短，USB/IP 和 UVC 模式影响抖动。 | 多一次原始帧写入和读取，最新帧语义避免积压。 |
| 实现 | 需 usbipd-win 和 UVC 兼容性，待现场验证。 | 独立 Windows 环境和本机共享目录，已完成合成文件接口互通。 |
| 同步 | WSL 采集和关节可共用单调时钟。 | 通过本地往返估计时钟映射、偏移与不确定度，记录帧号和两类时间戳。 |
| 资源 | USB 链路与单侧解码开销。 | 640×480 RGB 20 FPS 原始负载约 18.4 MB/s，另有文件系统开销。 |
| LeRobot | 使用 OpenCVCameraConfig 的单相机条目。 | 文件接口和单摄像头缓冲适配器，实际实时策略接入留待联测。 |

B 方案无网络监听，文件接口经本机 F 盘交换。Windows 和 WSL 已运行同一组合成测试，Windows 已写入一个跨系统测试帧，WSL 校验颜色值和序号。真实延迟、长期时钟漂移、USB2 传输模式和吞吐仍待现场。A/B 最终选择保留。[Microsoft WSL USB 文档](https://learn.microsoft.com/en-us/windows/wsl/connect-usb)

在本机 LeRobot 0.6.2 中仅构造并验证了 `OpenCVCameraConfig(index_or_path=0, fps=20, width=640, height=480, color_mode=RGB, fourcc="MJPG", backend=V4L2)`，配置条目名为 `camera`。设备编号与实际协商模式仍待现场。

单路相机使用 `observation.images.camera`，HWC RGB uint8，配对具名 float32 `observation.state` 和 `action`，以 task 字符串提交。LeRobot 0.6.2 写入器依据数据集 FPS 生成规则时间轴与索引，采集/关节时钟另记。训练和推理需一致的相机几何、色序和模型预处理，待将来实机确认输入节拍。使用真实版本 LeRobot 写入一个三帧合成 episode 并校验 Parquet 字段和时间戳。既有第三方双摄像头模型、权重、输入结构和 Action Adapter 完整保留。

## 离线验收

**SYNTHETIC_TEST / OFFLINE_VERIFIED**。WSL 和 Windows 各执行 `python -B test_offline.py`，各通过 **10/10**。另有 **3/3** 集成检查通过，总计 23 次通过。

| 证据 | 结果 |
|---|---|
| WSL `Tests/offline-test.log` | 配置、格式/RGB、时间戳/FPS/间隔估算、单帧和录像、传输、标定读取/拒绝/校正、单摄像头契约、读帧失败与释放。退出码 0。 |
| Windows `Tests/windows-offline-test-utf8.log` | 独立 OpenCV 环境运行同一组合成测试，退出码 0。原始 PowerShell 日志一并保存。 |
| `Tests/ros-test.log` | 真正的 ROS2 CameraInfo 和 cv_bridge RGB8 消息往返通过，退出码 0。 |
| `Tests/lerobot-test.log` | 真正的 LeRobot 0.6.2 数据集写入合成三帧，Parquet 时间戳约 0、0.05、0.10 秒，退出码 0。 |
| `Outputs/SYNTHETIC-windows-to-wsl.json` | Windows 生成共享帧，WSL 读取 shape [1,2,3]、RGB [255,0,0]、sequence 0。读写中无真实视频源。 |

本任务实机开启次数为零。F 盘 `Manifests/downloads.csv` 记录下载源和资源状态，`Manifests/SHA256SUMS` 与复读日志记录官方文件和验收证据。厂商 Git Blob SHA-1 和 Docker OCI Blob SHA256 用于检查上游内容。本地 SHA256 复读确认归档字节一致，也覆盖隔离样本的法证保留。隔离样本的本地 SHA256 一致并不视作 OCI 验收通过。
