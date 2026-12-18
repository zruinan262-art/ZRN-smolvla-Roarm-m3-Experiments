# CAM-FAST-TRACK-003 / CAM-DATA-001 / CAM-DATA-002

仅连接 CAM-001。Windows 始终通过已验证的 USB 设备路径选择摄像头。运行 WSL 工作站配置中的 OpenCV、NumPy 和 SciPy，复用 CAM-FAST-TRACK-002 的 Windows 环境及 720p MJPG 预览。

## 实时视觉和图像管理

```bash
bash ~/roarm_ws/vla_project/m3s/camera/fast_track_003/live.sh
```

调整相机位置时，可运行 `live.sh --keep-open --mode raw`。该入口从原图开始，并保持实时传输至按 Q 或 Esc 结束。

最大画幅现场确认使用 `live.sh --keep-open --capture-size 1920x1080 --mode raw`。设备按指定的原生 MJPG 输出尺寸协商，校正与训练录像入口仍要求已验收的 1280×720 配置。

三个窗口分别显示原始画面、选定像素空间的检测画面和 HSV。默认自动加载 CAM-001.7 实拍针孔参数。在图像窗口按 1、2、3 切换原始、针孔、鱼眼；参数不可用或分辨率不匹配时使用原始画面。切换后重新建立追踪，坐标和检测框使用当前画面的像素空间。检测窗口显示接收 FPS、采样序号缺口、Windows 采集 UTC 时刻及 F 盘剩余空间。采集序号缺口基于预定发布序号，包含发布失败、预览邮箱覆盖或接收滞后。在首次接收之前或最后接收之后的缺口不计入。Windows 读帧序号不会被误当作 20Hz 采样序号。预览源最多运行 5 分钟，达到上限后窗口标记为 STALE。

在图像窗口按 P 拍照，R 开始或停止记录，S 保存 HSV，Q 或 Esc 退出。拍照与采集输出均在 F 盘 `Outputs/CAM-FAST-TRACK-003`。界面记录的是该窗口实际收到的帧。需要保留每个预定样本时使用编号 JPEG 采集链路。

```bash
python3 -B ~/roarm_ws/vla_project/m3s/camera/fast_track_003/capture_store.py verify SESSION_DIR
python3 -B ~/roarm_ws/vla_project/m3s/camera/fast_track_003/capture_store.py import NUMBERED_PACKET_DIR --first 1 --limit 20
```

每次采集使用唯一会话目录。每个已提交帧有六位编号、原始传输 JPEG 内容和 JSON 元数据。元数据记录原始文件的处理模式、当时预览模式、内参版本、内参分辨率以及两份 YAML 的 SHA-256。原始 JPEG 可直接传给训练数据流程。校验覆盖 JPEG 解码、分辨率、大小、SHA-256、编号、顺序和重复；目录残留未提交写入时返回失败。导入参数 `--first` 指按文件名排序的第几个已有包，`--limit` 省略时导入至末尾。

## 固定 ROI

在 **CAM-001 Original** 窗口用鼠标拖出矩形，保留两个完整收纳盒、中央抓取区、机械臂操作区及边缘余量。Original 始终显示完整原图及选区轮廓。**C** 切换 Vision 的全幅或裁剪显示，HSV 检测在两种显示下都只处理选区。**W** 保存到 F 盘的 `Outputs/CAM-FAST-TRACK-003/roi.json`，**L** 读取，**X** 重置当前选区。要保存重置结果，再按 **W**。退出前以窗口上的 `ROI saved` 为准。

ROI 使用原始像素 XYWH 并绑定原始分辨率。分辨率不符时用全幅显示与检测。活动 ROI 使用原始像素空间，重置后可切回对应分辨率的内参校正模式。每帧保存完整原 JPEG，元数据记录用于检测的 ROI、源尺寸和裁剪尺寸。1080p 原图可直接保存，仍使用原尺寸及无匹配校正参数标记。

共享 Python 接口 `RawROI.apply(frame, output_size=None)` 确定裁剪与可选缩放，`convert_points` 负责 ROI 坐标与源坐标互转，`intrinsics` 对同一分辨率与同一像素空间的 K 或 P 左乘对应像素变换。转换使用 OpenCV 像素中心规则，原畸变系数保留。后续训练与推理可共用该接口。

## 状态同步

`state_sync.synchronize(images, states, joint_names, tolerance_ns)` 接受使用同一显式时钟域的有序数据。为每个图像事件返回最近状态、带符号的时间差及未匹配原因；等距时取更早状态。接口可显式复用低频机器状态，不插值或填补状态。合成和真实来源不能混用。当前只有合成时序验证，没有建立 Windows 摄像头到实机控制器的时钟映射，也没有生成 LeRobot 训练数据。

## 内参与像素坐标

两套内参来自 F 盘 `Calibration/CAM-001.7/capture.zwJXwC/results`。在 Python 中调用 `CameraGeometry.convert(points, source, destination)`，像素空间标识为 `raw`、`pinhole`、`fisheye`。保持完整 1280×720 坐标，校正画面的裁切可能使转换结果落在画布外。针孔候选在部分原图角落的逆投影未达到 0.01 px 回投校验，接口会报告具体点的索引。当前模式的检测框、掩膜和中心点直接在该模式计算，同空间转换保持坐标不变。实时校正映射按模型缓存。

[联合专项档案](../../records/CAM-001.7-INT.md) · [CAM-001.8 离线外参工具](../cam001_8/README.md)
