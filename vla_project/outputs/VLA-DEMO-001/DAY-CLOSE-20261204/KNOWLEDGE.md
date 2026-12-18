# HUM-030 理论初步学习

- HUM-030.1 Frame：坐标原点和轴的方向要一起指定。
- HUM-030.2 Pose：位姿包含平移、旋转和参考系。
- HUM-030.3 TCP：本实验以 hand_tcp 为末端参考，接近沿其 +X；抬升和撤离取 world +Z。
- HUM-030.4 Grasp Frame：实际代码将 grasp_frame_transform 表达在 hand_tcp 下。
  Cylinder 为 [-.030,0,0,0,0,0]，Sphere 局部 Z 为 -.015 m，其余项相同。
- HUM-030.5 Transform：实现 T·Rx·Ry·Rz，列向量从右侧开始应用。抓取和放置均调用
  ComputeIK::setIKFrame。实现先在规划参考系表示生成目标，再组合当前虚拟抓取框架
  的逆变换与求解连杆的变换，得到 IK 连杆目标。

依据为 UI-002/HUM-030.md 中的项目 pick_place_task.cpp 和本机 MTC compute_ik.cpp
实际源码核对。物体中心高度差不能直接推出实际 TCP 位移，运行位移取反馈 FK。
以上结论为理论初步学习与局部实现核对。HUM-030.6 TF2、.7 旋转、.8 逆变换、
.9 ComputeIK 精读、.10 运行反馈复算仍待学。
