# OFFICIAL-011-FAST-TRACK-001 · 2026-12-04 Asia/Seoul

从 DAY-CLOSE-20261204 的 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED 恢复。
OFFICIAL-011.1–.7 COMPLETED / DEVELOPMENT_VERIFIED。最终证据为 run-8f6gkz，
后台控制目录为 matrix-iUH2VT。独立 ROS 域 98，关闭后的节点、Action 和服务全空。
历史 OFFICIAL-010 SHA256 清单 1,225 项通过复核。

目标描述、有限中英文规则、服务、RViz 面板、Mock 接线、复现与归档均独立于历史版本。
测试使用 RViz 面板调用的同一服务；截图是运行中 RViz 窗口。16 条 P 正例、20 条 N
负例及 6 条 S 控制检查通过。Prepare 等待显式 Start，10 次准备过程均观测到
零新 Action UUID、零附着变化及零关节位移。重复请求和执行中改写由服务端拒绝。

## 八次完整抓放

T01–T04 为独立场景测试，T05、T06 各包含同一场景连续两次抓放。
下表的 FK 与 Action 来自运行反馈，净空来自所选候选的 FCL 筛选，单位为 mm。
每轮 MTC 状态 4、MoveIt 结果 1、8 个手臂与 3 个夹爪 Action 成功。
每轮 home_ok=true，释放后无附着。候选均为 #1 / 20，1 个通过筛选，19 个高成本候选未筛选。
这是要求的 8 次完整抓放数据。启动失败、拒绝与取消另行归档。

| 编号 | 指令 | Scene / 版本 | 实际目标 / 证据目录 | 抬升 | 撤离 | 净空 | XY 偏差 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| T01 | 抓取红色圆柱体 | 01 / 2 | red_cylinder / task-2 | 30.010393 | 30.010624 | 3.159690 | 27.508908 |
| T02 | 抓取蓝色球体 | 01 / 4 | blue_sphere / task-4 | 30.006536 | 30.010624 | 5.397030 | 15.759290 |
| T03 | Pick the red cylinder | 02 / 7 | red_cylinder / task-8 | 30.010259 | 30.010624 | 5.397030 | 15.759290 |
| T04 | Pick the blue sphere | 02 / 9 | blue_sphere / task-10 | 30.010306 | 30.010624 | 5.393980 | 20.835381 |
| T05a | 抓取红色物体 | 01 / 12 | red_cylinder / task-14 | 30.010246 | 30.010624 | 5.386000 | 13.936792 |
| T05b | 抓取球体 | 01 / 13 | blue_sphere / task-15 | 30.010259 | 30.010721 | 5.397030 | 9.744292 |
| T06a | Pick the sphere | 01 / 15 | blue_sphere / task-17 | 30.010259 | 30.010624 | 5.397030 | 15.759290 |
| T06b | Pick the cylinder | 01 / 16 | red_cylinder / task-18 | 30.010246 | 30.010721 | 5.386000 | 11.595322 |

实际候选轨迹复算的碰撞时间格最大间隔为 2.000 ms。
FCL 距离时间格最大间隔为 10.000 ms。
返回引导段仍独立于 30 mm 撤离。各轮非目标在验证场景与控制反馈中保持 ID 和位姿，
且未附着。起始/终止 CDR、各阶段 NON_TARGET 记录、运行场景反馈与 Action UUID 可逐轮复核。

T05 第二轮保留已放置圆柱，双物体最终水平间距 381.427729 mm。
T06 第二轮保留已放置球体，最终水平间距 378.887854 mm。
两组间隔均超过 22 mm，组内无需场景重置。强制非目标重叠夹具被筛选器拒绝，
文件为 `run-8f6gkz/collision-probe-28/review.txt`，该夹具无执行目标。

规划与筛选均完成取消测试。执行取消见 `run-8f6gkz/task-27`。
MTC=5、MoveIt=-7，取消请求被接受，两个控制器的取消回复为 0/0。
250 ms 静止窗口关节最大变化 0.000000 rad。
安全 Reset 恢复场景后，文本匹配及手动选择、规划、筛选、Reset 均通过。

## 日志与退出码

| 实际入口 | 退出码 |
| --- | --- |
| `bash build.bash` | 最终 0。早期构建失败退出 1，见 ERRORS.md。 |
| `bash vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/run-matrix.bash` | 首次矩阵状态 1。复跑最终状态 0。 |
| 最终 `start.bash` 的 launch、development、audit、graph-after | 0 / 0 / 0 / 0 |
| `python3 audit_runs.py run-8f6gkz runs` | 0，另有完整 matrix 审计 0 |
| Git 跟踪官方源码差异及暂存差异检查 | 0 / 0 |

首轮路径 run-FONJsY 和后续所有证据已保留。最终会话 MoveGroup 和 RViz2 都有
关停 -11。关停、XY 偏差、控制器及 Reset 偶发超时与 DDS 权限隔离仍开放。
历史独立验收缺项保留，未启动正式 A/B 或云端 GPU。

## 截图与入口

全部十张实际 RViz PNG 位于 run-8f6gkz。中文/英文解析、歧义拒绝、Prepare 等待、
红与蓝完成、两个连续顺序、Stop 与 Reset 各有证据。入口与复现命令见 USER-GUIDE.md、
REPRODUCE.md。暂停点 OFFICIAL-011.7，等待用户下一步指令。
