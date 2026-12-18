# OFFICIAL-013 · 复现

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/build.bash
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-matrix.bash
```

构建仅编译独立 ROS 消息包。矩阵启动本机 Tk 和 RViz2，使用新证据目录，
默认 ROS_DOMAIN_ID 100。验收包括图像及 CameraInfo/TF 配对、ROS 定位输出和截图。
`matrix.jsonl` 为用例结果，Lxx 的编号 JSON 保留每帧实际检测、定位、TF、标定与独立评分。
`camera-model.json` 保存基准光学矩阵和四条射线审计。每次运行使用新目录，
失败和历史记录保留。在 OFFICIAL-013 目录用 `sha256sum -c SHA256SUMS` 校验。
