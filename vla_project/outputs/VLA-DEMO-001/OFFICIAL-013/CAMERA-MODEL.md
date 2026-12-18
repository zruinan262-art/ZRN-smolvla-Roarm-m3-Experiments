# OFFICIAL-013 · 针孔模型与坐标方向

采用列向量和左乘。父帧为 world，子帧为 roarm_vision/camera/optical_frame 的
TransformStamped 表示子坐标在父坐标中的位姿。ROS 查询
`lookup_transform("world", optical_frame, image_stamp)` 提供光学坐标到世界坐标的映射。

```text
T_world_camera = [ R  C ; 0  1 ]
T_camera_world = [ Rᵀ  -Rᵀ C ; 0  1 ]
p_world        = T_world_camera p_camera
K              = [ fx  0  cx ; 0  fy  cy ; 0  0  1 ]
```

每次定位按检测帧的时间戳获取有效 CameraInfo，校验 K、零 D、单位 R 和 P=[K|0]，
并要求所用实际 TF 与帧戳一致。基准为 320×240，K 的 fx=fy=420 px，
cx=159.5 px、cy=119.5 px。L13 以两套不同 K 和变换验证该运行路径。
实际矩阵及原 TF、CameraInfo 保存在最终会话的 camera-model.json 和每帧 JSON。

```text
r_camera = K⁻¹ [u,v,1]ᵀ
r_world  = R r_camera
lambda   = (Z_plane - C_z)/r_world_z
P_world  = C + lambda r_world
```

未对射线做单位化。其光学 Z 分量为 1，lambda 是沿该射线参数化的光学 Z 深度，
欧氏射程为 lambda × ||r_world||。像素坐标右增加 u，下增加 v，与光学轴 +X、+Y 一致，
光学 +Z 朝目标。审计中心、两角及非整数像素的正反投影，并复核 RᵀR、det(R)
及互逆乘积。过期、缺失或错误帧 TF、坏标定、未知形状、非有限像素、平行射线、
非正 lambda 和越界返回无效结果。

像素质心是分割轮廓的一阶矩，可能偏离实体中心的透视像。评分器单独计算两者在图像上的差，
并用匹配后 XYZ 检查实际影响。Z 来自尺寸约束，无相机测深；基线通过时保留未修正质心。
