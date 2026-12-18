# OFFICIAL-012 · 复现与证据

在项目根目录运行以下命令。构建范围是本阶段的 ROS 检测消息 overlay。

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/build.bash
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-matrix.bash
```

矩阵在独立域 99 运行，在入口目录新建 run-*。matrix.jsonl 汇总各编号，frames.json
保留每帧时间戳、匹配及耗时。每个评分时间戳都有原图、红、蓝、合并 Mask 和标注图。
camera.json 保存实际 CameraInfo 和由 ROS 静态 TF 复算的外参，V12 另有失效状态证据。
运行耗时为 cv_bridge 转换和 OpenCV 算法耗时，帧率按评估进程接收连续结果的单调时钟计算。
定位误差是已知合成几何中心投影与图像轮廓质心的像素距离。

```bash
sha256sum -c acceptance-before.sha256
sha256sum -c SHA256SUMS
```

上述校验在 OFFICIAL-012 目录执行。SHA256SUMS 包含源代码和证据，生成的构建
和安装目录可在本机重新构建，运行时 PyCache 与验收清单自身不计入。
