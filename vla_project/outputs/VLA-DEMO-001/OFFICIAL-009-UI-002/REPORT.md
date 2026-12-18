# OFFICIAL-009-UI-002-FAST-TRACK-001 · 2026-12-04

## 球体用户验收

OFFICIAL-009-B.7 COMPLETED / USER_VERIFIED。原话“验收完成，下一步”及
run-JU7cby 的 146 个原始文件快照见 ../OFFICIAL-009-B.7-CLOSE。
两轮 task-7、task-9 均 MTC=4、MoveIt=1，手臂及夹爪全成功，home_ok=true。
抬升分别 30.010291 和 30.007777 mm，撤离均 30.010624 mm，净空均
5.39405 mm，放置后无附着。取消 task-1 静止核验通过。保留 reset-2 超时、
task-5 执行超时及恢复证据。旧圆柱独立验收仍是 EVIDENCE_INCOMPLETE。

## 架构、变更和失败记录

DESIGN.md 记录唯一 MoveGroup、FakeSystem 控制、管理器及切换状态。统一
工作区基于已经修复 Stop Task 稳定复核的球体版本，官方跟踪源码保持不变。
start.bash、startup.yaml、control.launch.py、target.rviz 为新入口与配置。
workspace/src 内为项目自有统一几何、版本门控、状态机和面板。
HUM-030.md 归档理论初步学习、实际参数参考系、乘法顺序及源码关系。
run-matrix.bash、interface_tests.py 与 review_matrix.py 分别启动、执行和
离线核验开发矩阵，截图由 RViz 窗口采集。

初次构建因 ROS 消息 BoundedVector 无法从 std::vector 赋值退出 2；
改用显式初始化列表后构建通过。首个测试 run-4Yso15 在 T04 的 MoveGroup
等待控制器时超时（MTC=6、MoveIt=-4）。手臂控制器晚约 1.13 s 返回成功，
整轮仍按失败保留。仅统一 Mock 流程设置 allowed_goal_duration_margin=2.5 s，
并保持 duration monitoring 启用。没有更改安全筛选门限、速度约束或控制器。
RViz 另启用 MTC 的 Old task handling=Remove，避免显示已销毁旧任务。

## 单会话 T01–T14

最终 run-TjmxOE，统一窗口、单一 MoveGroup、单一管理器和同一套 Mock。
96 域启动前和关停后为空，运行中核实所有必要节点、服务和 Action。
旧球体域 95 用户进程仍运行，未对旧会话发送操作或信号。

| 测试 | 结果 |
| --- | --- |
| T01 | Cylinder task-1 完整通过 |
| T02 | reset-2 恢复 Cylinder READY |
| T03 | switch-3 切换 Sphere，场景版本 3 |
| T04 | Sphere task-4 完整通过 |
| T05 | reset-5 恢复 Sphere READY |
| T06 | switch-6 切回 Cylinder，场景版本 5 |
| T07 | Cylinder task-7 完整通过 |
| T08 | reset-8、switch-9 后 Sphere task-10 完整通过，场景版本 7 |
| T09 | PLANNED 状态服务端拒绝切换 |
| T10 | SAFE 状态服务端拒绝切换；成功切换后 READY 直接 Start 亦被拒绝 |
| T11 | EXECUTING 状态服务端拒绝切换，GUI 选择框锁定 |
| T12 | task-12 取消接受、MTC=5/MoveIt=-7，250 ms 静止最大关节变化 0 rad，无活动 Action |
| T13 | reset-13 恢复 Sphere READY，switch-14 成功切 Cylinder |
| T14 | 10 次快速请求接受 1、拒绝 9，switch-15 验证唯一 Sphere、场景版本 11 |

| 目标与证据 | 版本 | 净空 mm | 抬升 mm | 撤离 mm | XY 偏差 mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cylinder task-1 | 1 | 3.15518 | 30.010339 | 30.010721 | 33.713834 |
| Sphere task-4 | 3 | 5.39405 | 30.007662 | 30.010624 | 11.339244 |
| Cylinder task-7 | 5 | 2.38632 | 30.007856 | 30.010806 | 22.573254 |
| Sphere task-10 | 7 | 5.39405 | 30.010291 | 30.010624 | 11.339244 |

每个成功任务候选 10 个，MTC=4/MoveIt=1，7 个手臂及 3 个夹爪 Action 全成功。
四轮 home_ok=true，执行终态各只有正确类型的目标且无附着。实际数据由反馈
FK 与场景 CDR 验证。碰撞 ≤2 ms、FCL 距离 ≤10 ms、净空 ≥2 mm；均为
离散安全采样。具体采样数和放置坐标见 matrix-summary.jsonl。
Reset/switch 的 CDR 核对包括基准 ACM、正确几何和位置、home/夹爪闭合及无附着。

截图位于 run-TjmxOE：cylinder-selected.png、sphere-selected.png、
cylinder-completed.png、sphere-completed.png、executing-switch-disabled.png、
stop-confirmed.png、reset-ready.png。部分继承的中文提示在当前 RViz 字体下显示为方框，
英文状态和数值仍可辨认。开发矩阵通过服务驱动，用户独立验收尚待进行。

最终测试退出 0，旧第一次矩阵退出 1。两次运行各自保留，最终 MoveGroup 和 RViz
关停仍记录 -11，96 域复核为空。保留 XY 偏差、Reset 偶发超时、关停异常和 DDS
权限隔离。Mock 附着仅验证模拟过程，真实摩擦夹持未验证。正式五对五 A/B 延期。
UI-002.1–.4 完成。UI-002.5 用户入口与文档准备完成，暂停等待用户亲自验收。
保持 GPU_PAUSED_BY_USER，未进入 OFFICIAL-010。
