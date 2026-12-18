# OFFICIAL-009-UI-002.5 · 用户独立验收

在本机 WSL 图形终端执行：

```bash
cd ~/roarm_ws && ROARM_UI_DOMAIN_ID=96 bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-002/start.bash
```

终端打印 Evidence Directory。统一窗口标题含 target.rviz。使用 RoArm Task Control，
查看 Target Object 下拉框和状态区中的目标几何、中心高度、抓取框架、场景版本与安全状态。

1. 等待 READY。Cylinder 执行 Plan Task、Check Safety、Start Task，等到 COMPLETED。
2. 记录界面显示的抬升、撤离（均须为 30±1 mm）和 home，同时观察放置后物体分离。
3. 点击 Reset Scene，待 READY 后在 Target Object 选择 Sphere，等待面板确认 Sphere。
   按步骤 1 执行，随后重置并切回 Cylinder。再交替运行一次。
4. 在 PLANNED、SAFE 或执行中查看选择框锁定。执行中的单独一轮点击 Stop Task，
   等待 STOPPED，随后 Reset Scene 回 READY，再切换另一种物体。
5. 结束从此会话终端 Ctrl+C，或关闭统一 RViz。若提示保存布局，选择 Discard。
   报告亲自观察的结果和 Evidence Directory，保留任何 ERROR 的证据。

切换由服务端核对无活动目标、静止、无附着以及 home/夹爪闭合，必要时执行
既有安全重置。ERROR 时先使用 Reset Scene。各轮保留 MTC 和控制器 Action、
候选净空、运行 FK、场景版本和 CDR。实验使用 Mock 控制与场景附着。
