# PHASE-02-RECOVERY-002

本地诊断采用安装的 Humble 位置控制接口与 JTC。SeededJTC 在激活时用本周期读取的 position state 预填已借用的 position command，然后调用原 JTC。它继承原有 Action、插值及取消行为。Gazebo 探针只读原生六轴和 base_link 位姿，诊断外壳检查原生速度、逐步位置差分及 ROS2 反馈。

在 ~/roarm_ws 运行。各输出目录必须是新的。构建用已安装依赖，产物写入回合证据目录的独立 overlay。复测示例见下文。

```bash
D=vla_project/demo/physics/recovery002
E=vla_project/outputs/VLA-DEMO-001/PHASE-02-RECOVERY-002
bash "$D/run.sh" "$E/repeat-new-startup" seed
```

模式 baseline 保留原 JTC，seed 使用项目 JTC。seed-action 会先完成稳定门控，再发送和取消 J6 目标，应在三次独立冷启动通过后使用。seed-flat001 和 seed-flat002 仅验证各工作台整机静止。可追加 left/right 进入 DIAGNOSTIC_ONLY 接近试验，后续参数 retime 或 high 对应本轮已记录的轨迹时间与预接近高度对照。完整抓取仍须作为独立诊断验收。禁止将此 overlay 用于真实机械臂。

证据与版本引用见该回合 SOURCE_AUDIT.md、timeline.jsonl 与逐组命令、状态及日志。
