# OFFICIAL-009-UI-001.8-CLOSE · 2026-12-03

**EVIDENCE_INCOMPLETE / PAUSED_BY_USER**。用户人工反馈已存档。独立运行中已核验一轮成功抓放；.8 整体仍待补证。

最新独立证据目录 [official009-ui-run-RsD3qV](../official009-ui-run-RsD3qV/)，启动约 22:35:58，首轮完成于 22:38:05（KST）。按独立运行目录、事件时间及主机进程树交叉定位。归档复制 40 个文件并逐一核对源文件和副本 SHA256。原运行仍在，归档为本次检查快照。

| 验收项 | 原始记录与结论 |
| --- | --- |
| Plan Task | events.log 记录 READY → PLANNING → PLANNED |
| Check Safety | PLANNED → CHECKING → SAFE。10 个候选中 1 通过、1 拒绝、8 未测试。第 2 个候选是唯一通过项，最小采样净空 5.39405 mm（gripper_link/table，approach object），超过冻结门限 2 mm。总采样 9179，距离采样 1877。第 1 个候选 1.84880 mm，被拒绝 |
| Start Task | SAFE → EXECUTING → COMPLETED。task-1/action.log、observe.jsonl、launch.log 一致。MTC goal 2ad0cf7caf867ecafad805f7dc0df5e0，ROS Action=4（SUCCEEDED），MoveIt=1（SUCCESS），手臂 7 个、夹爪 3 个成功结果 |
| FK 与 home | task-1/runtime-fk.json 的 ΔZ 抬升 30.010291 mm、撤离 30.010624 mm，均满足 30±1 mm。home_ok=true，执行终态另存 execution-end.cdr |
| 第二轮独立抓放 | 仅见 task-1、一个 Start 和一个 COMPLETED。第二轮独立 Action、FK、净空与 home 证据缺失 |
| Stop Task | 本轮无 stop 按钮、STOPPING/STOPPED、取消接受或静止验证事件。成功任务的 cancel_sent=0、cancel_accepted=0 |
| Reset Scene | 本轮无 reset 按钮、RESETTING → READY 或 reset-N。末态为 COMPLETED |

历史开发复验（含 BvArAT、Tye0xa）的多轮执行、软件取消及重置记录仅作历史对照。

## 未解决问题和暂停点

- OFFICIAL-009-ERR-XY-001 保持 OPEN。本轮放置偏差 ΔX=+8.278801 mm，ΔY=-7.748543 mm，XY 模长 11.339244 mm，ΔZ=+0.000137 mm。
- 历史 RViz2、MoveGroup、ros2_control_node 关停偶发 -11 保持 OPEN。本轮采集时用户会话仍运行，无退出码可核。
- 私有 Action 路由及本机 ROS 设置仍缺少 DDS 身份认证与权限隔离。
- 暂停于 OFFICIAL-009-UI-001.8，待用户指令及第二轮独立抓放、Reset Scene 与执行中 Stop Task 的证据。OFFICIAL-009-B NOT_RUN，GPU_PAUSED_BY_USER。

## 校验与记录

- 使用 sha256sum -c 复核历史清单，并记录同步前差异与实际摘要。共复核 18 份历史清单。UI-001 为 691 项匹配、12 项活动文档不匹配；DAY-CLOSE-20261203 同步前 55 项全匹配。更早清单还记录 OFFICIAL-008 历史报告、复现文档及 PHASE-02 的 physics 脚本摘要差异，详见 historical-sha256-check.log。OFFICIAL-FIRST-001 使用清单目录作为路径基准补核。
- RUN-SHA256SUMS 以工作区根为基准。SHA256SUMS 以本归档目录为基准，覆盖证据副本、核对结果和同步后档案快照。
- Git 分支 ros2-humble，HEAD b792457，较本地 origin/ros2-humble 引用领先 1。同步文件位于既有未跟踪目录。未暂存、提交或推送。
