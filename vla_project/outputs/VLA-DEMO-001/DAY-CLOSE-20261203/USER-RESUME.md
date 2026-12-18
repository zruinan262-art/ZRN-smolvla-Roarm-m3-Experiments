# 下次恢复 · OFFICIAL-009-UI-001.8

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-009-UI-001/start.bash
```

等待 READY 及三个控制器 active。在同一个 RViz 中完成两次：
Plan Task → Check Safety → Start Task → Reset Scene。每次等待重置回 READY。
单独一轮测试 Stop Task，核对取消及无活动控制器目标，再重置。观察双规划面板、
圆柱附着、抬升、放置、撤离和回 home；使用 RoArm Task Control 的执行入口。
保存实际观察、启动输出的 Evidence Directory 和任务结果。完整操作说明见
[UI 用户教程](../OFFICIAL-009-UI-001/USER-GUIDE.md)。结束时先让任务完成或确认
停止，再关 RViz。用户结果反馈前保持 WAITING_USER_VERIFICATION。
