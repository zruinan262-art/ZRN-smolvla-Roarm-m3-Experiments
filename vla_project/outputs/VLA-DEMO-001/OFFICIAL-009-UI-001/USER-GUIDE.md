# RoArm Task Control · 用户独立操作

先从原终端退出旧的本机实验。仅启动一次：

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/start.bash
```

保留 Displays、Motion Planning、Motion Planning Tasks 和 RoArm Task Control。
等面板 READY 和三个控制器 active。每次依次点击 Plan Task、Check Safety、
Start Task，观察附着、抬升、转移、下降、松爪、解除附着、向上撤离和回 home，
核对 COMPLETED 及两段 30±1 mm。再点击 Reset Scene 并等待 READY。
第二次从 Plan Task 重做。单独一轮在执行过程中点 Stop Task，等待 STOPPED
及取消确认，再按界面所示重置。停止是软件取消，不是硬件急停。

原 Motion Planning 或 MTC 面板用于规划及预览。执行使用 RoArm Task Control。
终端的 Evidence Directory 是本次会话路径，task-N、reset-N 各自保存证据。
若工作中关闭，先使用 Stop Task 并等结果，再关闭 RViz 或在前台 Ctrl+C。若 RViz 提示保存布局，选择 Discard。
保留日志，反馈 GUI 观察及证据目录。禁止进入球体对照阶段。
