## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[最终项目入口](../outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/01_PROJECT_OVERVIEW.md)

## DAY-CLOSE-20261205 · 当前记录

Demo 1 的当前入口见 [用户操作](USER_OPERATION.md)、[验收台账](ACCEPTANCE.md) 和 [暂停点](NEXT_TASK.md)。当前演示为本机 Mock，实际 π0 VLA 属于后续 Demo 2。

[当日归档及证据范围](../daily_logs/2026-12-05.md)

---

## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。

---

## VLA-DEMO-001 / PHASE-01 · 2026-12-01 当前状态

PROJECT-PAUSE-002 对本地 Demo V1 的开发暂停已解除。用户正式授权 V1，本轮授权执行范围为 PHASE-01 的本地只读审计及档案更新。D00–D08 已定稿，PHASE-01 已完成，当前停在 PHASE-02（限位工作台与官方夹爪真实物理抓取开发）开始前。V1 的 001.1–001.9 尚未执行；001.10–001.12 待独立授权。VLA-DEV-011 主线仍暂缓。GPU_PAUSED_BY_USER 继续有效。云控制台当前状态未复核。实机未获授权。

本轮禁止安装、启动仿真或控制、连接云端 GPU、修改官方源码、对外上传及 Git commit/push。历史暂停和授权条款见下文。

[最终决策](DECISIONS.md) · [复用审计](EXPERIMENTS.md) · [文件与证据](FILE_STRUCTURE.md)

以下为 D00 历史入口。

# VLA-DEMO-001 · 双技术路线

当前仅完成 DEMO-D00 的只读调查和讨论准备。D01–D08 中的方案、参数和工期都是待讨论建议。VLA-DEV-011 暂缓，保留实现与历史。Gazebo 物理抓取专项仍为 DEFERRED，本轮仅为 Demo 评估可选路线。

V1 使用规则语言解析、OpenCV 和 MoveIt2。V2 使用实际 π0 接收 RGB、关节状态和语言，生成 Action Chunk，再通过安全控制驱动同一 Gazebo 场景。V1 的用户独立运行与本人录屏验收通过后，V2 才可提请独立授权。

- [八项待讨论方案](DESIGN_DISCUSSION.md)
- [V1 开发顺序与文件分工](DEMO_V1_PLAN.md)
- [V2 边界与初步可行性](DEMO_V2_PLAN.md)
- [用户操作与录屏设计](USER_OPERATION.md)
- [验收标准与记录](ACCEPTANCE.md)
- [D00 实际调查](PROGRESS.md)
- [暂停点与待确认事项](NEXT_TASK.md)
