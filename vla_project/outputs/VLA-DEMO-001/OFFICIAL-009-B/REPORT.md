# OFFICIAL-009-B-FAST-TRACK-001 · 2026-12-03

OFFICIAL-009-B.1–.6 完成开发验收。OFFICIAL-009-B.7 已准备用户入口，等待独立验收。
圆柱 OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE。正式圆柱/球体各五次 A/B 仍在
原 B.6 计划下延期。UI-002 保留原计划，待球体通过用户验收后实施。GPU_PAUSED_BY_USER。

## B.1–.4 模型、规划与筛选

球体 SolidPrimitive::SPHERE，直径 20 mm、半径 10 mm；台顶 Z=0.150 m。
初始球心 (0.300, 0, 0.160) m，目标 (0.200, 0.200, 0.1601) m，
放置面偏移 0.0001 m。隔离代码使用官方 IKFast、TCP hand_tcp、沿 TCP +X 接近，
抓取虚拟框架 [-0.030, 0, -0.015, 0, 0, 0]（m/rad），生成器绕物体 Z
以 15° 步进取样。Mock 夹爪使用原 SRDF open/close（1.5/0 rad），机械臂原 home。
虚拟框架的 Z 偏移使同方向下 TCP 比球心高 15 mm。执行采用 world +Z 抬升和撤离。

run-fo7tmY 用圆柱虚拟框架直接尝试；25 个抓取姿态均未通过 IK 阶段，
开发返回 1，未发执行目标。将框架局部 Z 从 0 改为 −0.015 m 后获得完整解。
成功四轮各有两个候选因 link5/object 净空不足 2 mm 被拒绝，七个较高成本
未筛候选未执行。保留原 2 ms 碰撞、10 ms 距离、2 mm 非接触净空、ACM、
合法接触及关节约束。球体对台面支撑检测使用其实际半径 10 mm。
净空和无未允许碰撞是离散轨迹筛选结果。

## B.5–.6 开发数据

| 轮次 | 证据 | 规划 s | 候选/所选 | 最小净空 mm | 抬升 mm | 撤离 mm | XY 误差 mm |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 首轮 | run-xoRmdB/task-1 | 2.359555 | 10/#3 | 5.39405 | 30.007285 | 30.010624 | 11.339244 |
| 复验 1 | run-81fadF/task-1 | 2.230819 | 10/#3 | 5.39405 | 30.010291 | 30.010624 | 11.339244 |
| 复验 2 | run-81fadF/task-3 | 2.262102 | 10/#3 | 5.39405 | 30.010291 | 30.010624 | 11.339244 |
| 复验 3 | run-HO4Ap6/task-1 | 2.136131 | 10/#3 | 5.39405 | 30.010291 | 30.010624 | 11.339244 |

每轮 MTC=4、MoveIt=1，7 个手臂及 3 个夹爪 Action 均成功。
FK 由实际控制器返回的关节反馈重算。四轮 home_ok=true、执行结束无附着；
球心均约 (0.208279, 0.192251, 0.160100) m。成功会话的重置 CDR 确认
球体回到 (0.300, 0, 0.160) m。首轮及复验 1、3 有 9,017 次碰撞采样和
1,844 次距离采样，复验 2 为 9,587/1,958；最近对为 gripper_link/table，
位于 approach object。完整结果见 development-summary.jsonl 和各轮原始证据。

run-81fadF 第三次启动时外层命令退出 143。task-5 保留规划、候选、
执行中记录，缺成功终态和运行 FK，记一轮中断。run-HO4Ap6 使用空域、
新进程和新场景完成第三个成功复验。

## 交付与历史

start.bash、sphere.yaml、control.launch.py、sphere.rviz 和 workspace/src
提供独立用户入口、配置、Mock 环境及隔离版任务实现。graph.py、development.py、
interface_tests.py 记录通信隔离并驱动面板服务。observe.py、runtime_measure.py、
review_runs.py 记录和复核实际反馈及 CDR。screenshot.py 截取实际 RViz。
USER-GUIDE.md 与 REPRODUCE.md 提供手动及开发复现。

圆柱历史清单复核：A 307 项及 UI-001 691 项匹配，分别 12 项活动文档摘要差异；
两个既有独立归档清单分别 60、110 项全匹配。详见 history-before.log。
环境见 ENVIRONMENT.md。保留原 XY、关停 -11、DDS 权限和已有恢复议题。
Mock 附着仅证明模拟流程，真实摩擦夹持未验证。

## B.7 软件取消与独立用户入口

run-WrKRFi 的 Stop 请求被接受（MTC=5、MoveIt=-7），首次 250 ms 窗口
关节最大变化约 0.00207 rad，原静止判定正确返回 ERROR。新球体副本最多复核
八个 250 ms 窗口，阈值仍为 0.0001 rad，每个未稳定窗口单独保存 CDR，
未验证静止时仍进入 ERROR。run-RphewR 最终实证 MTC=5、MoveIt=-7、
cancel_accepted=1、控制器取消 0/0，首个采样窗口的最大关节变化为 0 rad，
无活动 Action，进入 STOPPED。随后 Reset MTC=4、MoveIt=1，球恢复初始
位姿且无附着，关节返回 home/夹爪闭合，状态 READY。此次复验未触发后续窗口。

run-RphewR/stop-confirmed.png 显示最终 Sphere 面板和 STOPPED。
run-xoRmdB/cycle-1-completed.png 显示首轮完成时真实界面，其中标题仍沿用
早期 Cylinder 标签。该标签已在隔离副本修正，run-HO4Ap6 的截图显示
最终 Sphere 标签与运动末段；其任务成功由 Action 和运行 FK 证明。
最终 95 域图谱为空。用户的 91 域会话仍保留。入口待用户点击五按钮验收。
