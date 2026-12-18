# OFFICIAL-014-FAST-TRACK-001 · 2026-12-04 Asia/Seoul

OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。从 OFFICIAL-013.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。
复核了 010、011、012、013 的 6,650 项历史证据及实际源码。013 最终 detect.py、
011 的文本解析器和 MTC 阶段源码经逐字节对照保持一致，见 compatibility.log。

视觉估计建场景，5 mm 非目标包络安全筛选与独立真值 FCL 分别执行。
相机渲染、估计场景和评分审计分开。独立审计只返回准入结果。
候选、安全与释放证据见各 task 目录。用户 Start 前检查帧龄 ≤0.45 s，
源帧晚于本次请求，位置差 ≤2 mm，且审计世界未变化。

| 用例 | 证据 | 规划估计 XYZ m | 定位 XY mm | 感知/真值净空 mm | 抬升/撤离 mm | 放置 XY 偏差 mm |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| F01 | run-8d8Y9Q/task-1 | 0.299236 0.049496 0.175000 | 0.915 | 5.356/5.397 | 30.005/30.011 | 13.967 |
| F02 | run-8d8Y9Q/task-3 | 0.299906 -0.050021 0.160000 | 0.096 | 4.739/5.397 | 30.010/30.011 | 15.762 |
| F03 | run-8d8Y9Q/task-7 | 0.299377 -0.050565 0.175000 | 0.841 | 5.396/5.396 | 30.010/30.011 | 15.815 |
| F04 | run-8d8Y9Q/task-9 | 0.299961 0.049934 0.160000 | 0.077 | 5.394/5.394 | 30.010/30.011 | 20.840 |
| F05a | run-UELQ2S/task-1 | 0.299236 0.049496 0.175000 | 0.915 | 5.357/5.397 | 30.010/30.011 | 13.967 |
| F05b | run-UELQ2S/task-2 | 0.299906 -0.050021 0.160000 | 0.096 | 5.397/5.397 | 30.010/30.011 | 9.741 |
| F06a | run-UELQ2S/task-4 | 0.299906 -0.050021 0.160000 | 0.096 | 4.738/5.397 | 30.010/30.011 | 15.762 |
| F06b | run-UELQ2S/task-5 | 0.299236 0.049496 0.175000 | 0.915 | 5.397/5.397 | 30.010/30.011 | 11.565 |
| F07 | run-driCgU/task-2 | 0.281901 0.066486 0.175000 | 1.213 | 5.385/5.385 | 30.011/30.011 | 32.193 |
| F08 | run-driCgU/task-4 | 0.314848 -0.070133 0.160000 | 0.202 | 5.396/5.396 | 30.010/30.011 | 17.252 |

上述 10 轮的所选轨迹均有 2 ms 碰撞与 10 ms FCL 时间格审计、
MTC=4、MoveIt=1、8 次手臂与 3 次夹爪 Action 成功、home_ok=true、释放后无附着。
受保护非目标保持原位。连续组同场景重新感知，并与第一轮真实反馈释放位置交叉核对。
新位置 F07/F08 使用冻结的独立世界种子、原图、检测以及真实 MTC 轨迹。
吞吐、轨迹候选、独立坐标、关节反馈和渲染释放位置见逐任务记录及 matrix-results.json。
矩阵中其他尝试（含未完成的释放生命周期）保留于 ERRORS.md 与原始运行目录。

## 安全及界面
- S01 STALE_VISION（run-driCgU）
- S02 STALE_VISION（run-driCgU）
- S03 STALE_VISION（run-driCgU）
- S04 INVALID_LOCALIZATION（run-driCgU）
- S05 UNKNOWN_TARGET（run-driCgU）
- S06 AMBIGUOUS_TARGET（run-driCgU）
- S07 TARGET_NOT_FOUND（run-driCgU）
- S08 TARGET_CHANGED（run-driCgU）
- S09 NON_TARGET_CHANGED（run-driCgU）
- S10 Edited command invalidated previous authorization（run-driCgU）
- S11 execution mutation rejected（run-driCgU）
- S12 No safety authorization（run-driCgU）
- S13 duplicate Prepare and Start rejected（run-driCgU）
- S14 MTC canceled with stationary feedback（run-driCgU）
- S15 reset and visual world rebuild（run-driCgU）
- S16 {'manager_subscriptions': ['/_roarm_control/execute_task_solution/_action/feedback', '/_roarm_control/execute_task_solution/_action/status', '/_roarm_control/gripper/_action/feedback', '/_roarm_control/gripper/_action/status', '/_roarm_control/hand/_action/feedback', '/_roarm_control/hand/_action/status', '/parameter_events', '/roarm_vision/localizations'], 'audit_subscriptions': ['/parameter_events', '/roarm_evaluation/mock_truth']}（run-driCgU）
- S17 INCOMPLETE_VISION（run-driCgU）
- S18 TRUTH_WORLD_CHANGED（run-driCgU）
- S18-FCL offline non-target overlap rejected（run-driCgU）
- UI Detect & Localize, no motion; screenshot retained（run-driCgU）

SAFE 等待确认、拒绝与停止均保留实际 RViz2 截图。最终任务面板内嵌 RGB 与检测图，
显示来源、图像年龄、像素与 XYZ、匹配 ID、场景版本及安全授权。
Start Task 通过显式服务确认。没有自动执行、实机连接或云端计算。

## 退出码和收尾

最终组合取 run-8d8Y9Q 的 F01–F04、run-UELQ2S 的 F05/F06、run-driCgU 的 F07/F08。
前两个会话后续阶段中断，个别通过轮次已分别离线审计。F05b 早期运动完成但渲染释放
核对失败的那次证据保留，最终 F05b 来自独立复验。

build.bash 最终退出 0。初始 6 次控制目录状态为 1，最后 matrix-Otc8vn 状态为 0。
run-driCgU 的 launch、development、audit、graph-after 均退出 0。关停日志另有
MoveGroup/RViz2 -11、相机/定位 Python wait-set 退出 1，保留完整 ROS 日志。
关停后域 101 节点、服务和 Action 图为空。S14 记录 MTC=5、MoveIt=-7，取消接收；
250 ms 决定静止，无活动 Action，关节最大变化 0 rad。S15 安全 Reset 后重新建场景。

最终界面证据 run-driCgU/unified-vision.png、F07-safe.png、F07-completed.png、
F08-completed.png、S14-stopped.png、S15-reset.png，旧场景及连续组保留自己的截图。
全部失败与修复归档在 ERRORS.md。OFFICIAL-014.8 已暂停，GPU_PAUSED_BY_USER。
DEMO-V1 有待验收计划，未开始录制、最终验收或 π0 推理。
