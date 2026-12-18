# CAM-FAST-TRACK-002 · CAM-001 机器视觉

2026-12-11 Asia/Seoul · AUTO-DEV-001 + FAST-DEV-001 · 从 CAM-FAST-TRACK-001 恢复。

**暂停点 `CAM-FAST-TRACK-002 / CAM001_720P_20HZ_SHORT_RUN_VERIFIED / TRACK_ID_CONTINUITY_OPEN / FACTORY_CALIBRATION_UNVERIFIED`**

## .1 帧率、延迟和丢帧

DirectShow 在三个分辨率均协商为 MJPG。先设宽高、请求 30 FPS，最后设置 FOURCC。以下各档约 15 秒，Windows 解码后经 F 盘历史 RGB 最新帧邮箱交付。延迟从 Windows 读帧返回到 WSL 完成接收，时钟估计不确定度约 ±8.91 ms。

| MJPG 档位 | Windows 读帧 FPS | WSL 接收 FPS | 发布→接收 | 发布到接收丢失 | 延迟中位 / P95 |
|---|---:|---:|---:|---:|---:|
| 640×480 | 39.56 | 24.95 | 593→375 | 36.76% | 57.59 / 96.12 ms |
| 1280×720 | 19.69 | 16.12 | 287→243 | 15.33% | 102.38 / 133.33 ms |
| 1920×1080 | 14.85 | 11.18 | 172→168 | 2.33% | 168.67 / 213.31 ms |

发布失败分别为 1、9、51 帧，故从 Windows 读帧到 WSL 的总损失分别为 219/594、53/296、55/223。Windows FPS 为 OpenCV 读帧返回率。摄像头 USB 源端无独立帧计数器。原始曝光与 USB 上游缓冲未计入延迟。

**20Hz 模式选用 720p MJPG + 编号 JPEG 文件。** 30.012 秒内 Windows 读帧 1,792 次，59.71 FPS，实际选取并接收 600/600 帧，19.94 FPS，发布和接收丢帧均为 0。最长接收间隔 101.45 ms。延迟估计中位 / P95 为 14.03 / 53.64 ms，运行内两端时钟偏移发生变化，本次估计不确定度 ±65.92 ms，仅作参考。300 秒 720p MJPG 运行与持续严格 50 ms 间隔仍待验证。历史 RGB 结果见 `mjpg.K51Ovl`，20Hz 证据见 `mjpg.28LeQK`。中断的 JPEG 最新帧对照 `mjpg.JBAESj` 缺少 WSL 收尾时钟，未纳入比较。

## .2 控件只读检查

| 控制 | 范围 | 步长 | 当前值 | 支持 |
|---|---:|---:|---:|---|
| 亮度 | −64 到 64 | 1 | 0 | 手动 |
| 白平衡 | 2800 到 6500 K | 1 | 4600 K（自动） | 自动、手动 |
| 曝光 | −13 到 −1（DirectShow 值） | 1 | −6（自动） | 自动、手动 |
| 对焦 | — | — | — | 本设备 DirectShow 驱动未提供，查询返回 0x80070490 |

仅查询 GetRange / Get。有效原始证据为 `mjpg.9LX7ru/controls.json`。[Microsoft DirectShow 控件说明](https://learn.microsoft.com/en-us/windows/desktop/DirectShow/configure-the-video-quality)

## .3–.6 视觉实现与验证

- 独立实现四颜色 HSV、开运算、轮廓、边界框、像素中心、面积以及长轴旋转角。以颜色、速度预测及一对一最小距离关联跟踪，支持短时遮挡。复用 Demo V1 的颜色分割及轮廓特征做法，冻结版本无修改。
- 对 600 帧实拍回放并从 9 帧逐张标注 36 个可见目标。原始阈值与 38 px² 面积门限产生 302 次误检。现场配置采用画面面积 0.5% 门限，并调整绿色 HSV。对同一批抽查帧复验得到 0 漏检、0 误检，仍有 3 次抽查间 ID 变化。四个实物可见，同色双目标只在合成序列验收。600 帧检测、追踪和绘制的 P95 为 17.07 ms。
- 合成 100 帧，五物体含两个红色目标及一个短时遮挡。495 个可见目标，0 漏检、0 误检、0 ID 变化。斜放长轴 31° 的误差小于 2°。
- 原图、检测/FPS/物体信息、HSV 调节三窗口在 WSL 实拍回放和 CAM-001 短时实时采集均已验证。实时入口证据见 `mjpg.BmHITD/preview.result.json`。保存键 S，退出键 Q 或 Esc。运行命令与参数见 [视觉工具](../camera/fast_track_002/README.md)。
- `mjpg.28LeQK/vision-final.json` 和 `vision-final-overlay.jpg` 为最终证据。旧 `vision-verification.json` 使用单帧坐标覆盖移动画面，误检与漏检统计作废。现场调参和复验用同一批样本，独立光照、更多实物及真实同色双目标待后续验证。

## .7–.8

CAM-003 与双摄像头按用户指令暂缓。本轮只有 CAM-001。

## CAM-DOC-006 · Yahboom 中文资料

官方入口返回百度网盘分享，提取码验证通过，成功读取 59 个目录中的 127 个文件条目。中文基础教程和源码可见，源码目录含 `CameraPreview.py`、`opencv_apps.zip`、`yahboomcar_ws.zip`。公开目录响应未返回可直接下载的文件地址。对中文摄像头参数 PDF 和预览示例的下载探测停在这一点，未重复下载既有 60 个文件。目录证据保存在 `CAM-001/Official/Chinese/share-inventory.json`。


### CAM-DOC-006 · 用户下载后的本地源码核对

从 `F:\USB camera\AI视觉USB摄像头` 读取中文 AR 教程、`opencv_apps.zip` 和 `yahboomcar_ws.zip`。两份源码 ZIP 的大小与网盘清单一致。中文 `AR视觉.pdf` 第 1、3、6 页讲解现场棋盘格标定，示例使用 `ost.yaml` 或 `astra.yaml`。

`yahboomcar_ws.zip` 包含 `yahboomcar_ws/src/yahboomcar_visual/AR/USB_camera.yaml`、`CSI_camera.yaml` 和 `astra.yaml`，三个示例均为 640×480。USB 样例为 `head_camera`、`plumb_bob`，内参矩阵为 `[[502.85907, 0, 326.62551], [0, 510.08583, 226.37207], [0, 0, 1]]`。USB 样例与 CSI 样例的投影矩阵完全相同，内参矩阵不同。随包的 `simple_AR (copy).py` 读取 USB YAML 并请求 640 像素宽度。USB YAML 缺少 OV2710、148°、硬件版号、设备标识和标定误差。当前 1280×720 采集模式与 640×480 样例的宽高比不同，也没有成像裁剪或缩放关系的厂商证据。

CAM-001 的 720p 厂家内参匹配仍待验证。视觉配置保持原始像素输入。实机内参需要匹配型号及分辨率的厂家文件，或另行安排 720p 棋盘格标定。

### CAM-DOC-006 · 完整下载复查

复查下载目录的 52 份 PDF（文本层），另直接查看《摄像头参数.pdf》中 148° 模块及后续型号的图片规格页。148° 模块页给出外形尺寸、视场规格和配件。另一个规格表标示 BL-500W-335、105°，归属不同型号。相关页面未提供 CAM-001 的相机矩阵或畸变系数。

对新下载的 4.76 GB Docker OCI 离线包进行只读静态检索，15 个镜像层均完成文件枚举及候选配置内容扫描。找到两份层历史中的 `head_camera.yaml` 和工作区的 USB、CSI、Astra YAML，共五个候选，均为 640×480。Docker 中的 `USB_camera.yaml` 与源码 ZIP 中的文件 SHA-256 完全相同（`8fab2d5ec43c70f207342172cbdec48c03983611f532ef6bf1ea26453f855bf9`）。两个 `head_camera.yaml` 的矩阵与 Astra 示例一致，仅相机名不同。没有发现可对应到 CAM-001 硬件版本及 1280×720 模式的参数。本轮未应用内参。
