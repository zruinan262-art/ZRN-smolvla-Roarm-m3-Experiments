# DEMO-V1-OPTIMIZATION-001 · FAST-TRACK

2026-12-06 · Asia/Seoul  
SYNTHETIC_RENDERED_RGB · MOCK_KINEMATIC_EXECUTION

## P0 抓取对齐

EXP-001 使用相同 Scene 01 的红圆柱记录比较。旧版在实际 TCP 坐标系的横向
附着坐标为 −9.658 mm，离本次校准目标 −2.800 mm 为 6.858 mm。优化后为
−2.906 mm，差 0.106 mm。优化模型在采集到的附着反馈样本中，无可测
相对平移或旋转变化。实际闭合反馈约 0.60001 rad。抬升、放置和返回
Home 均经过现有碰撞与独立真值审计。结果不代表实机接触、夹持力或摩擦验证。

- 旧运行：扩展版 run-vUrPNl/task-1。
- 新运行：run-5B8yuO/task-1。
- IK 求解残差：evidence/optimized-one.log，日志节点 grasp_center。
- FK、规划关节、活动指和附着坐标：evidence/grasp-comparison.json。
- 优化前后 RViz 抬升截图：evidence/before-attached-lift.png、
  evidence/after-attached-lift.png。各自的实验与测量来源见后文。

## P1 和 P4 场景与界面

保留实时 PlanningScene 机器人、工作台、物体和规划计算所需碰撞体。
关闭额外 MTC 机器人、场景叠加和旧轨迹模型。保留任务树，用采样 TCP
控制点显示真实获准路径。抓取期间检查实时场景的附着 ID 与世界 ID，
附着反馈样本没有同 ID 同时出现在两个集合。Start、Reset 或切换时清除
已批准路径标记。任务状态区顶部显示当前阶段，区域、障碍物和落点单独显示。

## P3 障碍物

Scene A 成功抓放见 run-IuB9Hz/task-2。Scene B 增高 4 mm 后，原位置
的箱体与校准抓具开爪扫掠发生规划约束，初次方案没有完整解。沿搬运参考
路径前移箱体，从开爪区域退开。新 B 在 run-u5QVyp/task-3 完成，目标
释放误差 0.154 mm。感知和真值的直连参考均命中箱体；替代路径分别通过
10,122 个碰撞样本、2,070 个距离样本。感知/真值最小净空为
2.930/2.566 mm。场景箱体与对应地面边界、放置框见 before-scene-b.png
和 after-scene-b.png。Scene C 在 run-FwDnus 拒绝执行并通过显式 Reset。

## 可复查的测量边界

资源通过每秒采集启动进程的后代进程 CPU 和 RSS。CPU 是采样范围内各
进程累计时间差之和。RSS 是各进程 RSS 之和的峰值，共享页可能重复统计。
基线和新运行的系统负载会变化，单次结果为观测值。原生 ComputeIK 的
内部调用总数无直接计数；已记录项目自有 Place IK 调用和新抓取 IK 残差数。

Scene B 的独立对照为 reference/run-qXQaKb → run-QcIpHG。实测前→后：
MTC 规划 2.192→0.854 s，Place IK 日志 15→3 次，检测帧处理耗时
中位数 1.971→0.218 ms。Prepare 至完成 61.022→59.485 s，Start
至完成 16.200→20.078 s。CPU 为 188.26→220.64 CPU·s，采样峰值累计
RSS 为 1,438.19→1,506.50 MiB。单候选感知和真值检查重叠后的筛选
用时 37.510 s。新版完整轨迹采样点为 10,484 个碰撞样本及 2,142 个
距离样本，两份独立审计均通过。此对照的 EXP-002 同时验收，系统负载不同。
规划和检测时间有改善，动作执行时段及进程资源没有下降。
原始数据见 evidence/performance-obstacle.json。前一版串行筛选也已
独立保存于 evidence/performance-obstacle-before-audit-overlap.json。

## P2 分类回归与性能

两套布局各完成 4 件，失败 0 件，安全 Reset 通过。英文为 run-EzwdJq，
中文为 run-hHc13a。最终为两红两蓝、四槽无重叠、未留附着。最终场景
槽位 XY 最大误差分别为 1.365 mm 和 1.337 mm。逐目标释放 FK 和候选
验收见运行目录，最终四目标列表见 evidence/final-slots.json。

| 指标 | 扩展英文 | 优化英文 | 扩展中文 | 优化中文 |
|---|---:|---:|---:|---:|
| Start 至队列验收 s | 231.256 | 175.235 | 235.309 | 170.564 |
| 成功轮内 MTC 规划范围 s | 0.770–1.711 | 0.554–1.740 | 0.838–1.657 | 0.523–1.834 |
| Place IK 日志调用总数 | 98 | 56 | 121 | 57 |
| 检测帧中位耗时 ms | 1.683 | 0.128 | 1.717 | 0.122 |

基线完整队列来自已封存实测。另一次带 RViz 和资源采样的基线复测在
两件完成后中断，CPU 对照只取首 60 秒的实测区间。英文基线→优化的
累计 CPU 为 179.18→198.01 CPU·s，峰值累计 RSS 为
1,499.85→1,474.82 MiB。完整的 CPU 总量降幅没有可比数据。
新旧的首分钟内任务阶段和系统负载不同，量测完整范围见
evidence/performance-sorting.json。

按原门限，旧外红槽的开爪候选被拒；外红槽外移后，首次真值检查仍
报告约 1.975–1.980 mm 固定指净空。外红目标增加 0.55 mm 位形余量后，
复测独立净空分别为 2.525、2.530 mm。本轮捕获的最小净空始终用于
筛选实际候选。原失败文件保留。

## P5 验收、故障与保护

完整回归见 ACCEPTANCE.md。全流程 12 次抓放，另有 Stop、Reset、
旧授权拒绝和不可行拒绝测试。切换控制不发送执行 Action。
原未加载 RViz 的试跑出现完整 PlanningScene 反馈缺失，两种版本
都保持 Mock 释放闭锁。完整分类使用默认 RViz 入口完成。原版
记录进程在复测有过停止迟滞，优化版只读记录回收采用明确时限。
MoveGroup、RViz 及个别 Python 实验进程关停仍有异常退出记录，
功能 PASS 和清理日志分别归档。

DEMO-V1-STABILITY-001、DEMO-V1-EXTENSION-001 与
OFFICIAL-009-UI-002、OFFICIAL-010–014 证据清单经复核通过。
Git 跟踪源码、CP-001 及稳定入口均保留。本轮未执行 Git commit、
push、reset，未开启 GPU、模型或实机。

工程交付为 COMPLETED，三实验及矩阵为 DEVELOPMENT_VERIFIED。
环境相关的无界面完整场景反馈及部分上游进程退出问题为 BLOCKED。
用户独立验收及录制为 PENDING_USER_ACCEPTANCE。

最终取消使用 run-KHy8NX。MTC 状态 5，MoveIt −7。控制终态后的
250 ms 采样静止且无活动 Action，Reset 通过。最终集成在 run-k8S70F
拒绝旧授权且 MTC 目标计数为 0。
