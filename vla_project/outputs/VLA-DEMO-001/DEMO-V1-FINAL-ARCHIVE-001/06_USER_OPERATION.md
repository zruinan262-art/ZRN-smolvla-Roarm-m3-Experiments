# 用户操作

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

在 WSL 图形桌面退出旧 Demo，保持启动终端可见。

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/start.bash
```

| 实验 | 演示操作 |
| --- | --- |
| EXP-001 | 选 Scene 01，输入 `Pick and place the red cylinder.` 或 `Pick and place the blue sphere.`，Prepare 后等 SAFE，再 Start。观察抬升、放置、Home，随后 Reset。 |
| EXP-002 | 输入 `Sort all objects by color.`，Prepare 并等待 SAFE，再 Start，观察四件入红蓝区域与 Completed 4。 |
| EXP-003 | Scene A 运行红圆柱。Scene B 检查橙色障碍、DROP 与青色轨迹，按物体分别 Prepare、Start 和 Reset。Scene C 检查红圆柱不可行与无授权，再 Reset。 |

执行中用 Stop Task，等待 STOPPED 后 Reset Scene。关闭可从启动终端 Ctrl+C，检查 run-* 中的日志与 graph-after.log。覆盖层缺失时，按历史操作指南使用现有 Humble 环境构建。历史版本目录的 SHA256 清单属于 OPT-010 当时快照，本次以冻结 Tag 和结项清单核对。

[界面及手动步骤](../DEMO-V1-FINAL-REFINEMENT-001/USER-GUIDE.md) · [当前参数](../DEMO-V1-BUGFIX-002/REPORT.md)
