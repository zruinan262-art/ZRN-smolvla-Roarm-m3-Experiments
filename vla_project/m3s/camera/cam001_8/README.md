# CAM-001.8 棋盘格外参准备

输入已有的 1280×720 原始棋盘图和 F 盘上的新 JSON 文件路径。默认使用针孔模型，用 `--lens fisheye` 可切换。命令示例使用已采集的验证图。

```bash
python3 -B vla_project/m3s/camera/cam001_8/extrinsics.py \
  /mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.7/capture.zwJXwC/validation/012.png \
  /mnt/f/VLA_Resources/Camera/CAM-001/Calibration/CAM-001.8/board-pose.json
```

工具检测 54 个角点，按 0.019 m 间距建立板坐标。原点为排序后的第一个内部角点，X 沿角点行，Y 沿角点列。棋盘存在 180° 排序歧义。现场需要用物理标记确认原点方向，必要时使用 `--reverse`。单张图的姿态对应拍摄该图时的棋盘位置。

solvePnP 使用无畸变归一化射线。平面 Homography 将同一射线映射至棋盘平面米制坐标。Python 接口支持板坐标与相机坐标互转、板坐标投影到指定像素空间，以及像素与板平面求交。独立定位参考通过 `--validation-csv` 提供，表头为 `u,v,x_m,y_m`，像素来自相同固定相机和板姿态下的原图，参考板坐标应为拟合点之外的独立实测位置。省略 CSV 时只用同一照片中交错留出的 27 个棋盘角点评分。

输出中的父帧是 `cam_001_optical_frame`，子帧是 `cam_001_checkerboard_frame`。平移单位是米，旋转为 XYZW 四元数。Python 接口 `to_ros_message(transform, stamp)` 接受调用方提供的 ROS2 时间戳并生成 `geometry_msgs/TransformStamped`。调用方仅在已确认棋盘相对相机固定时才适合广播静态 TF。正式相机与机械臂基座的变换需要基座实测对应点与独立验收。

```bash
source /opt/ros/humble/setup.bash
python3 -B vla_project/m3s/camera/cam001_8/verify_offline.py
```

验收命令读取已有 CAM-001 JPEG 包及棋盘图，并生成合成坐标和 ROS2 消息验证。回放照片、短录制与报告写入 F 盘唯一会话目录。
