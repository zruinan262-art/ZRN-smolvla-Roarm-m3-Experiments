# VLA-DEMO-001 PHASE-02 本地诊断

当前停在 001.4.3。带机械臂的启动反馈超速，动态接近、闭合及抬升未执行。此目录保存 DIAGNOSTIC_ONLY 项目文件。工作台与控制定义均在新输出目录生成，每次运行使用新的输出目录。

在 `~/roarm_ws` 内运行。以下例子是无工作台和球体的启动观察，仅载入已存在的只读 J6 插件并检查本地控制器。它不会发送 Action 目标。

```bash
bash vla_project/demo/physics/run.sh \
  vla_project/outputs/VLA-DEMO-001/PHASE-02/001.4.3-new-observation \
  001 settle 0 --empty-control --native-probe
```

第三个参数 `bench` 只验证工作台、球体和接触，`settle` 仅进行启动门控。左右目标运动入口属于尚未验证的后续诊断，并受相同安全门控。本阶段禁止实机和云端。完整证据及计划见上级 EXPERIMENTS.md 和 NEXT_TASK.md。
