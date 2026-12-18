# OFFICIAL-013 · 运行定位监视器

在本机图形终端运行。

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/start.bash
```

Tk 窗口显示软件渲染 RGB、OpenCV 目标、像素中心、世界估计、内参、状态及两类时间戳。
RViz2 独立场景显示工作台、相机坐标轴、射线、估计中心和估计几何。
黄线是相机到估计中心的射线，轴为红 X、绿 Y、蓝 Z，白色十字为估计中心。
默认界面仅显示估计，无评分真值叠加。图像过期后清除有效标记。
关闭定位监视器可退出本轮会话。
