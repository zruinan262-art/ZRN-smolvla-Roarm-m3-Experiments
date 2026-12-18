# CAM-FAST-TRACK-001 · CAM-001 实机接入

2026-12-11（Asia/Seoul） · 从 M3S-CAM-SW-001.12 恢复。保留其原暂停点。

**暂停点 `CAM-FAST-TRACK-001 / CAMERA_INTERFACE_VERIFIED / PENDING_ROBOT_SYNCHRONIZATION`**

CAM-001 为 HD USB Camera `05A3:9230`，DirectShow 索引 1，经 USB 设备路径匹配后才打开。Windows PnP 正常，签名有效的 Microsoft `usbvideo.inf` 版本 `10.0.26100.10248`。用户原 Windows 相机照片 1920×1080、24 bit，原路径文件 SHA256 复读一致。录像和 CAM-003 备用摄像头测试按指令跳过。

## CAM-STORAGE-001

Windows Camera Roll 通过 Known Folder API 改为 `F:\VLA_Resources\Camera\CAM-001\Outputs\Camera Roll`。WinRT `KnownFolders.CameraRoll` 返回同一路径，曾执行 F 盘实际写入验证。新的 1920×1080 三通道 JPEG 是 Windows OpenCV 实拍并写入此目录。Windows 相机应用没有另行触发拍照。旧照片保持 `C:\Users\localuser\Pictures\Camera Roll`，内容哈希未变。实验数据均写入 `F:\VLA_Resources\Camera\CAM-001\Outputs\CAM-FAST-TRACK-001`。

## 方案 B 实测

各档先做约 5 秒纯采集，再做约 12 秒 Windows→WSL。五分钟测试另在 720p 执行。表中丢失是显示为 WSL 未收到的发布序号，以成功发布量作分母。末列来自修正时钟往返计算后的独立短测。延迟从 Windows 读帧返回到 WSL 完成读取，包含转换和传输；不含采集曝光与 USB 上游缓冲。

| 档位 | 实际格式 | 纯采集 FPS | 并行采集 / WSL FPS | 发布→收到 | 发布丢失率 | 延迟中位 / P95（ms） |
|---|---|---:|---:|---:|---:|---:|
| 480p | YUY2 | 29.84 | 29.41 / 20.90 | 351→251 | 28.49% | 103.13 / 169.78 |
| 720p | YUY2 | 9.95 | 9.95 / 10.02 | 120→120 | 0.00% | 52.60 / 88.53 |
| 1080p | YUY2 | 4.97 | 4.97 / 5.00 | 60→60 | 0.00% | 169.08 / 189.88 |
| stability | YUY2 | — | 9.95 / 9.93 | 2981→2981 | 0.00% | 未采用首轮延迟 |

五分钟稳定性为 **300.07 秒**，共采集 2984 帧，读帧错误 0，发布错误 3，最长采集间隔 118.18 ms。初轮时钟往返公式错误，首轮延迟作废；五分钟 FPS、序号和丢失统计仍有效。独立短测的时钟不确定度估计为 ±41.79 ms。摄像头 USB 源端丢帧无独立计数器，实际交付 FPS 与传输序号丢失分开统计。

DirectShow 初始三档请求 MJPG 和 30 FPS，实际均为 YUY2。另将 FOURCC 最后设置后，结果如下。

- 1280×720，实际 MJPG，59.07 FPS。
- 1920×1080，实际 MJPG，29.68 FPS。

## LeRobot 和剩余验收

LeRobot 0.6.2 的真实图像特征 `observation.images.camera` 校验通过，形状 `[720, 1280, 3]`、RGB uint8。只保留单帧证据。未生成训练数据集，未构造或填充关节状态及动作。机械臂实机同步待独立验收。

保留人工标定、Docker 修复、百度网盘补件、usbipd-win 安装及 CAM-003 测试的暂缓状态。真实机械臂零控制指令。Demo V1 冻结、Action Adapter 锁定、GPU 和 DISK-CLEAN-002 暂停。
