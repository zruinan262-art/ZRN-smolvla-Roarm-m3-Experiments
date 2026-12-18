# OFFICIAL-012 · 软件渲染视觉监视器

在本机图形终端启动。默认显示 Scene 01。
```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/start.bash
```

启动后显示 Raw RGB、Detected Objects、Red Mask、Blue Mask、检测数、类别、像素中心、
源时间戳、状态和帧率。SYNTHETIC_RENDERED_RGB 为软件透视成像。关闭该窗口退出本次会话。
可附加 `monitor V02` 等参数查看另一视觉场景。Combined Mask 通过 ROS 发布，
在矩阵中与原图和标注一起归档。

从干净的独立目录重建时，先运行同目录 build.bash。完整矩阵入口为 run-matrix.bash。
安装环境不需要 Gazebo 或外部服务。默认域 99，启动器检查所选域空闲。
