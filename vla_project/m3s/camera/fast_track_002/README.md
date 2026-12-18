# CAM-FAST-TRACK-002 运行入口

在本目录运行。复用 F 盘已有 Windows OpenCV 环境及 WSL 的 OpenCV、NumPy 和 SciPy。Windows 通过 DirectShow 的 USB 设备路径选择 CAM-001。

| 命令 | 用途 |
|---|---|
| `bash benchmark.sh raw` | 三档 MJPG 和历史 RGB 最新帧邮箱对照，测量交付 FPS、丢帧和延迟 |
| `bash benchmark.sh sample` | 720p 按 20Hz 采样 30 秒，编号 JPEG 帧和时间戳写入 F 盘 |
| `bash benchmark.sh controls` | 只读查询曝光、亮度、白平衡和焦距控制 |
| `GDK_BACKEND=x11 bash benchmark.sh preview` | 720p 实时预览，最多采集 5 分钟，按 Q 或 Esc 关闭 |
| `GDK_BACKEND=x11 python3 -B vision.py --frames /mnt/f/VLA_Resources/Camera/CAM-001/Outputs/CAM-FAST-TRACK-002/mjpg.28LeQK` | 以 20Hz 目标回放本轮实拍并使用同一检测和追踪界面 |

HSV 窗口用颜色滑条切换红、黄、蓝、绿，六个滑条实时调整阈值。按 S 保存到 F 盘的 `hsv.json`。红色允许 Hue 起点大于终点，表示跨越 179/0。应用默认最小轮廓面积为画面面积的 0.5%，可用 `--min-area-fraction` 调整。长轴角度以图像 x 轴为基准，范围 [0,180°)，近圆或近方形显示空值。像素坐标从左上角开始。
