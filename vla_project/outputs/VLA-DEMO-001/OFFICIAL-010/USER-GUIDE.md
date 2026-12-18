# OFFICIAL-010.7 · 用户操作

在本机 WSL 图形终端运行：

```bash
cd ~/roarm_ws && ROARM_UI_DOMAIN_ID=97 bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-010/start.bash
```

使用标题含 multi.rviz 的窗口和 RoArm Task Control 面板。每次终端打印
Evidence Directory。等待 READY，检查 Scene 与两个目标的颜色、位置和 ID。

1. 用 Scene 选择 Scene 01 或 Scene 02，用 Target Object 选择 Red Cylinder 或
   Blue Sphere。面板会显示所选目标与另一个障碍物、几何、抓取框架和任务状态。
2. 依次按 Plan Task、Check Safety、Start Task。观察只有选定目标被抓放。
   COMPLETED 后核对运行抬升及撤离均 30±1 mm、回到 home、物体已解除附着。
3. 连续抓放时，直接选择另一个尚未放置的目标并重复三按钮。首个物体应留在
   第一放置区，第二个去独立放置区。若要重新初始化两个物体，再用 Reset Scene。
4. 活动期间 Scene 与 Target Object 会锁定。独立一轮在执行中按 Stop Task，
   等 STOPPED，再按 Reset Scene 等 READY，确认两个物体恢复。
5. 关闭本次 RViz 或从本次启动终端 Ctrl+C。若提示保存布局，选择 Discard。
   反馈观察结果和 Evidence Directory，保留异常日志。

本项目使用已知规划场景和 Mock 控制。
