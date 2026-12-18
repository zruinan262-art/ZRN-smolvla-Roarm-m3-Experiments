## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[十二份结项文档及校验目录](../outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/12_ARCHIVE_MANIFEST.md)

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

运行入口仍位于 DEMO-V1-FINAL-REFINEMENT-001/start.bash。Scene B 布局在 vision/catalog.py，规划及双重审计由 roarm_task_control 管理。独立报告、原会话、回归截图和 SHA256 归档位于 DEMO-V1-BUGFIX-002。

[专项报告及证据](../outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-010 · FINAL-UI-LAYOUT · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

保存 RViz 最终默认比例，扩大任务树名称列，完成六行控制按钮与状态区布局。
默认左、中、右实测 420/822/540 px。保留原视觉、规划和安全逻辑。
完成三实验切换和 EXP-001 蓝球抓放冒烟，复核授权、停止、复位与 ROS 图清理。
开发验收 DEVELOPMENT_VERIFIED。精确暂停点为
PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。

[交付报告](../outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-008–009 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

OPT-008 将 RViz 左栏由 599 px 缩到 300 px，中央场景由 633 px 增到
932 px。右侧保持 550 px，双预览保持 247 × 170。Qt 超宽内容通过滚动
视口访问，分隔条可拖动，重启恢复布局。视觉及安全授权冒烟通过。
本地版本归档范围为当前版源码、脚本、配置和本轮专属档案。
暂停点为 PENDING_USER_ACCEPTANCE，等待最终人工验收及视频录制。

[交付报告](../outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-VISUAL-CONSISTENCY-001 · 2026-12-06

视觉一致性版独立保留，原版与历史证据继续留存。

[本轮报告、证据和暂停点](../outputs/VLA-DEMO-001/DEMO-V1-VISUAL-CONSISTENCY-001/REPORT.md)

---

## DEMO-V1-EXTENSION-001 / FAST-TRACK · 2026-12-06

扩展目录包含 start.bash、build.bash、control.launch.py、stability001.rviz、vision/、workspace/src/、verify.py、evidence/、run-*/、DESIGN.md、USER-GUIDE.md 与 REPORT.md。

[本轮报告与暂停点](../outputs/VLA-DEMO-001/DEMO-V1-EXTENSION-001/REPORT.md)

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

证据位于 ../outputs/VLA-DEMO-001/DAY-CLOSE-20261202/，包含官方源文件、固定提交比对、历史逐项校验、改前快照、只读环境及 SHA256SUMS。

---

# PHASE-02-RECOVERY-005

独立离线评审位于 ../outputs/VLA-DEMO-001/PHASE-02-RECOVERY-005/。SOURCE_AUDIT.md、CONTROL_ARCHITECTURE.md、EFFORT_SAFETY.md、HISTORICAL_FAILURES.md、ROUTE_COMPARISON.md、DYNAMIC_TEST_PLAN.md 和 SHA256SUMS 定义本轮成果。原始历史证据和更新前档案快照保留。

# PHASE-02-RECOVERY-004

physics/recovery004/ 保存历史力与时序分析、空世界起抬重放和微量起抬脚本。outputs/VLA-DEMO-001/PHASE-02-RECOVERY-004/ 保存对照数据、边界分析、时间窗口、SHA256 与历史文档快照。

# PHASE-02-RECOVERY-003

physics/recovery003 保存历史时序、STL/IK 筛查、物理诊断入口与汇总。physics/SEEDED_JTC.md 是独立控制基线技术记录。RECOVERY-003 证据目录保存原始消息、候选、场景、SHA256 和前置文档快照。

# PHASE-02-RECOVERY-002

physics/recovery002/ 保存项目适配器源码、本地 ROS overlay 构建定义、原生探针和运行脚本。对应 outputs/VLA-DEMO-001/PHASE-02-RECOVERY-002/ 保存源码审查、完整试次、时间线、历史快照及 SHA256SUMS。

# PHASE-02 文件与证据

- physics/ 保存项目自有的 scene.py、geometry.py、audit_scene.py、bench_probe.py、trial.py、run.sh 与 README.md。
- ../outputs/VLA-DEMO-001/PHASE-02/ 保存逐试次的 world、项目派生模型、参数、控制配置、命令、Gazebo 与 ROS 日志、接触/状态时间序列和退出码。
- geometry-final.log 与 static-scene-final.log 提供网格、受限 IK、颜色交换与离散间隙证据。
- 001.4.3-empty-world-native/launch.log 保存只读 J6 原生速度记录。
- phase01-document-snapshot/ 保存本次修改前 PHASE-01 归档文档的原字节，供旧清单复核。SHA256SUMS 以 ~/roarm_ws 为校验根。

# PHASE-01 文件与证据

- `~/roarm_ws/AGENTS.md` 提供项目工作规则。授权同步于 `~/roarm_ws/learning_records/PERMISSIONS.md`。
- `~/roarm_ws/src/roarm_main/roarm_description/urdf/roarm_m3/roarm_m3.xacro` 及对应 `meshes/roarm_m3/*.stl` 提供官方原始几何；`roarm_moveit/config/roarm_m3` 是控制/规划配置根；`roarm_moveit_mtc_demo` 是官方多阶段示例。
- `~/gazebo_learning/roarm_m3_sim/` 保留既有 URDF、控制器、world、相机、工具、`records/EXPERIMENTS.md` 完整实验档及 `logs/GZ-FAST-009/` 原始输出。
- `~/lerobot_waveshare/` 与 `~/lerobot_v033/` 是独立本地源码检出，当前安装的 Waveshare Python 发行包版本与 v2.1 数据格式版本分别记录。
- 本目录 `DECISIONS.md` 是现行决策，`ACCEPTANCE.md` 保留现行及历史验收口径，`DEMO_V1_PLAN.md` 维护 PHASE-02 详细步骤，`EXPERIMENTS.md` 维护复用审计，`NEXT_TASK.md` 记录准确暂停点。
- `../outputs/VLA-DEMO-001/PHASE-01/` 保留只读检查脚本、命令和退出码、历史校验输出及最终 Git 复查。`SHA256SUMS` 的相对路径以 `~/roarm_ws` 为基准。
- 原始证据清单沿用 Gazebo 工程的 `SHA256SUMS`，以及 VLA 工程 `outputs/VLA-DEV-011`、`outputs/DAY-02`、`outputs/DAY-02/04-raw-cloud`、`outputs/DAY-03` 各目录的 `SHA256SUMS`。权重元数据位于 `models/pi0_old_8f50aac/weight-verification.json`。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

归档包括 media/、source/、records/、evidence/、ARCHIVE-REPORT.txt、LEARNING-INDEX.txt、LOCAL-CODEX-INSTRUCTIONS.txt、SHA256SUMS、VERIFICATION.json。source/ 包括固定提交tar、离线Git bundle、全部Demo阶段证据和记录前后快照。
