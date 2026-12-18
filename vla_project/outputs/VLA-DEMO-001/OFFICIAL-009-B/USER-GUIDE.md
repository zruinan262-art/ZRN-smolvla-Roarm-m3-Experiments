# OFFICIAL-009-B.7 · RViz 球体独立验收

从本机 WSL 图形终端运行：

```bash
cd ~/roarm_ws && bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-B/start.bash
```

入口使用本机 ROS 域 95 和独立证据目录。终端输出 Evidence Directory，
窗口标题包含 sphere.rviz。使用 RoArm Task Control 面板操作。

1. 等待 READY，依次点击 Plan Task、Check Safety、Start Task。
2. 观察球体的附着、抬升、放置、解除附着、撤离和回 home。确认 COMPLETED，
   抬升和撤离均为 30±1 mm。
3. 点击 Reset Scene 等待 READY。确认球体恢复至原位，再完成一轮独立抓放。
4. 重置后单独起一轮。执行中点击 Stop Task，等待 STOPPED，再点击 Reset Scene。
   若恢复失败，请保留错误日志。Stop Task 是软件取消。
5. 操作结束后从本次球体终端 Ctrl+C，或关闭球体 RViz。若提示保存布局，选择 Discard。
   反馈观察结果和 Evidence Directory。

本实验使用 Mock 控制器和规划场景附着，真实摩擦夹持未验证。
