# OFFICIAL-012 · 相机与二维检测

| 图像来源 | 审查结论 |
| --- | --- |
| A 项目自有软件渲染 | 采用。NumPy 实现透视主光线与桌面盒体、封盖圆柱、球体的最近交点，双倍采样后由 OpenCV 下采样。直接针对几何求可见表面与遮挡。 |
| B Gazebo Classic | 本机有 Gazebo 11.10.2，GZ-FAST-006 保存 320×240 RGB8 原始 PPM 与 31 帧、15.00 仿真帧/秒证据；同一历史项目的无附着夹持未通过。留作需另行授权的备选，本轮未启动。 |
| C 真实 USB 相机 | 未来实机阶段再评估。本轮未接入。 |

OFFICIAL-011 的 RViz Mock 用于显示规划场景和验证控制链。此次独立软件成像的图像来源
标为 SYNTHETIC_RENDERED_RGB。桌面尺寸 0.400×0.500×0.100 m，中心 (0.300,0,0.100) m，
台面 Z=0.150 m。圆柱高 0.050 m，圆柱与球的直径均为 0.020 m。V01 与 V02 保留
OFFICIAL-011 的 ±0.050 m Y 坐标交换及中心高度。视觉变体单独定义在 render.py。

固定 Eye-to-Hand、透视 320×240、目标 15 FPS。光心为 world (0.68,0.28,0.46) m，
朝向 (0.30,0.00,0.16) m。光学坐标采用右、下、前手性，发布 world 到
roarm_vision/camera/optical_frame 的静态 TF。Image 与 CameraInfo 同一帧时间戳，
默认 rgb8，V09 用 bgr8。焦距 fx=fy=420 px，主点 (159.5,119.5) px，畸变为零。
Image 用 sensor_msgs，检测用本项目生成的 DetectionFrame/Detection 类型。
已安装的 image_transport 和 RViz Image Display 经只读核对，当前运行使用原始 ROS
图像话题与 Tk 监视器。

camera_node、detector_node 和 monitor 各自进程运行。检测节点仅订阅 Image/CameraInfo，
按时间戳配对，验证编码、尺寸、步长、标定及递增的图像时间戳。输入年龄上限 0.45 s，
无有效图像时发布空检测状态。评分进程按像素距离配对并拿投影真值评分；
它不会回传真值或检测提示。无运动 Action、PlanningScene 订阅或三维定位。

OpenCV 转 HSV。红 H=0–10 与 170–179，蓝 H=100–132，S≥105、V≥55，使用 3×3
椭圆开运算，截取外轮廓。面积下限 38 px²。圆形度为 4πA/P²。形状综合旋转外接矩形
长宽比、圆形度、填充率、凸包实心度和多边形顶点，具体阈值见 acceptance.json。
带遮挡、贴图像边缘或不一致的轮廓返回 UNKNOWN。确定分类出自几何启发式。
detection_id 为单帧局部索引，中心为轮廓矩。检测状态每个对象独立，帧也有有效状态。
