# DEMO-V1-BUGFIX-001 · FAST-TRACK

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

基准为 DEMO-V1-FINAL-REFINEMENT-001 / OPT-010，Git HEAD
`782ca6dbcc381b4aa8a6eae8f61ef477785d72a5`。原始故障会话和修改前 Git 快照见
`evidence/run-QNmHKT/`、`evidence/before-782ca6d.tar`。

## 事发会话

- 红圆柱命令匹配 OBJ-003。场景里的 OBJ-001 是红球，OBJ-002 是蓝球，OBJ-004 是蓝圆柱。
- 三次 `move to pick` 失败有 MoveIt `INVALID_MOTION_PLAN` 和明确的 `link5/OBJ-003`
  在途碰撞证据。失败轨迹分别在索引 24/30、32/38、36/42 被拒绝。现场也有同一抓取位姿的
  安全候选，因此证据支持采样轨迹失败。失败任务的 IK 阶段有候选进入连接阶段。
- 安全筛选还拒绝了三次能生成完整 MTC 解的计划。感知场景在 `move to pick` 的
  `link5/OBJ-001` 最小净空约 1.764、1.882、1.547 mm。第二次独立真值审计记录
  1.479 mm。这些结果低于既有 2 mm 要求。
- 三次 MTC 失败的事件时间附近均有约 66–76 ms 的已定位源帧。第三次历史安全全拒绝
  附近出现过较长定位断档。碰撞证据和视觉断档分别成立。面板按相同源时间戳、同 frame ID、
  同尺寸、场景 epoch 和 450 ms 帧龄同时显示或清除双图。
- 历史会话共记录 5,273 条已定位帧。源帧间隔中位 66.660 ms，79 次超过 450 ms，最长
  2,466.532 ms。ROS 时钟与单调时钟相邻增量的最大差约 0.469 ms。原会话没有保存逐帧
  RGB 消息接收记录，无法逐点重建用户看到 566.101803 ms 的截图。
- 基准开发复测以普通 `bash start.bash` 启动实际 GUI，点击并输入红圆柱指令。
  一个空输入请求被拒绝。随后一次 Prepare 达到 SAFE，另四次 Plan 和先前一次 Plan
  都生成完整解。此轮局部复测未单独触发相同碰撞。后续 GUI 回归的
  `run-cXVbF3` 在第二次独立抓放中再次得到两个相同阶段的
  INVALID_MOTION_PLAN，分别记录 link5/OBJ-001 与 link5/OBJ-003 接触。
- `git show --stat HEAD` 和 OPT-009→OPT-010 差异显示本次基准提交修改了 Qt 面板、
  RViz 布局、验收脚本及档案。该提交无 MTC 构建、视觉节点或抓取参数修改。

## 修改与证据

- Manager 在 EXP-001 的 Prepare Task 最多尝试三轮。前一轮必须是无完整解或全部候选安全
  拒绝。每次重试获取请求后新帧、核对完整场景及目标、检查控制器空闲，并对成功生成的
  候选执行既有感知场景和独立真值安全审计。场景变化、视觉无效和用户取消仍拒绝。
  手动 Plan Task 同样对无完整解进行有界重试，完整安全审计通过 Check Safety 执行。
  未经 Check Safety 的手动计划保持 PLANNED，拒绝 Start。失败规划也保存阶段描述和耗时。
  Stop 在等待视觉时触发，记录 Observation canceled。
- 定位端在完成计算后再核对源帧 450 ms 门限。Qt 按时间戳更新两张预览，避免同一帧重复缩放。
- 首轮修复回归实测相机连续发布，最大间隔 89.888 ms。检测结果出现 23 次超过
  450 ms 的间隔，最大 1,867.013 ms。第二轮仅调整 RGB 和检测图像 QoS 后，
  首个抓放会话仍有断档。仅回环 UDP 试验也有断档。
  最终让检测器和 RViz 预览订阅保留原始 header 的无损 PNG 路由。CameraInfo、TF 和
  原始图像诊断路由保留。原始图为 540,672 B，实测 PNG 约 8–17 KB。
  EXP-001 最终连续处理 2,843 对同 stamp/frame ID 的 PNG，最大间隔 83.482 ms，
  证据支持大图像路径的传输/配对断档，具体 DDS 内部丢包机制未单独证实。
- Reset 继续通过闭环验证控制器空闲、Home/close、已脱离、基准 ACM、现场场景、
  且采用 Reset epoch 后的有效视觉才可返回 READY。历史和本轮日志分别保存。
- 原界面布局、控件和统一四物体几何来自 OPT-010。碰撞检测、关节约束、2 mm 净空和 450 ms 门限沿用基准。

## 实际命令

从 `~/roarm_ws` 执行。下文 `<demo>` 是
`vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001`。

- `git status --short`、`git log -5 --oneline`、`git show --stat HEAD` 核对开发基准。
- `cp -an <demo>/run-QNmHKT <bugfix>/evidence/` 保存原会话。
- `git archive --format=tar --output=<bugfix>/evidence/before-782ca6d.tar HEAD <demo>` 保存基准。
- `bash <demo>/start.bash` 启动正常 RViz，使用 X11 现场输入与截图，基准会话 `run-kJT8Zd`。
- `bash <demo>/build.bash` 从现有 Humble 工作空间编译，两个包完成。
- `ROARM_UI_DOMAIN_ID=124 ROARM_REGRESSION_SUFFIX=-bugfix001 bash <demo>/evidence/run-regressions.bash bugfix-picks layout1 obstacle-b obstacle-c visual-pair-expiry` 运行首轮矩阵。
- `ROARM_UI_DOMAIN_ID=126 ROARM_REGRESSION_SUFFIX=-bugfix001-qos bash <demo>/evidence/run-regressions.bash bugfix-picks layout1 obstacle-b obstacle-c visual-pair-expiry` 运行 QoS 调整矩阵。
- `ROARM_UI_DOMAIN_ID=127 FASTRTPS_DEFAULT_PROFILES_FILE="$PWD/<demo>/dds-local.xml" ROARM_REGRESSION_SUFFIX=-bugfix001-udp bash <demo>/evidence/run-regressions.bash bugfix-picks` 核对仅回环 UDP。
- `ROARM_UI_DOMAIN_ID=128 ROARM_REGRESSION_SUFFIX=-bugfix001-png bash <demo>/evidence/run-regressions.bash bugfix-picks layout1 obstacle-b obstacle-c visual-pair-expiry` 运行 PNG 矩阵。
- `env ROARM_UI_DOMAIN_ID=129 ROARM_REGRESSION_SUFFIX=-bugfix001-controls bash <demo>/evidence/run-regressions.bash bugfix-manual sort-stop` 验证手动规划安全门及执行中 Stop。
- `python3 <bugfix>/evidence/summarize.py RUN_DIR...` 汇总帧龄、断档、真实失败次数与计划耗时。

## 专项验收

| 项目 | 证据 | 结论 |
| --- | --- | --- |
| A | run-Kq6EMS | 红圆柱三次独立抓放和三次 Reset 通过。第二和第三次各有一项净空拒绝，重新规划后通过。 |
| B | run-Kq6EMS | 蓝球一次抓放和 Reset 通过，放置偏差 0.142 mm。 |
| C | run-vwdo5d | 分类完成 4/4、剩余 0、终态失败 0，耗时 111.606 s。蓝球首次候选净空拒绝，第二轮成功。 |
| D | run-CpzXRd | Scene B 红圆柱避障抓放完成，规划 0.416 s，放置偏差 0.154 mm。 |
| E | run-pVh2kP | Scene C 规划 0.297 s 后安全拒绝。Start 被拒绝，随后 Reset 是该会话唯一 MTC goal。 |
| F | run-Kq6EMS、run-10zZRM、run-CX3gHC、run-pVh2kP | 准备中和执行中 Stop 均停止。执行中取消得到接受，250 ms 静止采样和无活动 Action 后进行 Reset。ERROR 复位通过。 |
| G | run-Kq6EMS | 四个旧令牌均返回 STALE_COMMAND_OR_AUTHORIZATION，无新增运动目标。手动 PLANNED 阶段也拒绝 Start。 |
| H | run-Kq6EMS、run-lzHKxk | EXP-001 的 2,843 对 PNG 连续配对。相机受控暂停时双图一起清除，恢复后按相同源时间戳和 TF 同步出现。此测试没有运动目标。 |

正常抓放 A–D 共 12 次 MTC 规划产生 12 个完整候选，安全审计通过 9/12，完整抓放 9/9。
三次净空拒绝计入失败次数。E 的一次预期无解、受控 Stop 及早期两次 INVALID_MOTION_PLAN
复现独立保留。A/B 规划耗时 0.392–0.466 s，C 为 0.385–0.487 s。
手动 Plan → Check Safety → Start 也完成抓放。

H 的面板帧龄为正常 67.716 ms、受控暂停 584.605 ms、恢复 42.982 ms。
A/B 定位发布源帧龄 p50 16.406 ms、p95 48.289 ms、最大 82.369 ms。
C 的两处双图间隔为 933.429、999.846 ms，均发生在执行中移动物体的轮廓重叠阶段。
此时检测记录持续生成，但部分检测为 UNKNOWN，原有四类完整条件抑制标注图。
C 已定位源帧的最大间隔 77.755 ms。

基准与复位截图尺寸均为 1844 × 966。RGB、Detection、右侧控件和任务树对应区域像素一致。
RViz 配置及启动参数与 HEAD 字节相同。原故障和 Scene C 复位后均验证 Home/close 和零附着。
所有专项的功能退出码为 0，ROS 图清空。MoveGroup –11 和 RViz –11/–6 关闭异常保留在
process-verification.log 中。

## 启动与暂停点

    cd ~/roarm_ws
    bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/start.bash

DEMO-V1-BUGFIX-001  
PENDING_USER_REACCEPTANCE_AND_VIDEO_RECORDING
