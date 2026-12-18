# 三个实验最终结果

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

开发验收依据 BUGFIX-001/002 的专项日志。人工运行依据用户会话和成片。成片 RViz 标题栏显示 run-5KPcjh，该会话 21:28:12 启动，与 21:28:04 原录像起始时间相符。run-847yD8 是更早的独立人工会话。

## EXP-001 — Vision-Guided Pick and Place

合成 RGB 经 OpenCV 分类，利用 CameraInfo、同帧 TF 和已知物体中心高度得到 XYZ。规则解析从受支持的自然语言提取颜色、形状和动作，MTC 执行规划和抓放。BUGFIX-001 开发验收红圆柱连做三次、蓝球一次，每轮复位。成片会话蓝球和红圆柱分别完成，日志中的放置 XY 误差为 0.142 和 0.154 mm。[BUGFIX-001](../DEMO-V1-BUGFIX-001/REPORT.md) · [录制会话](evidence/run-5KPcjh/events.log)

## EXP-002 — Automatic Object Sorting

对象为红球、蓝球、红圆柱、蓝圆柱。按颜色分入 RED ZONE 和 BLUE ZONE，任务队列逐个感知、规划、审计及执行。BUGFIX-001 开发会话 4/4 完成，111.606 s，终态失败 0。录制会话 4/4，剩余 0，终态失败 0，110.515 s。[开发证据](../DEMO-V1-BUGFIX-001/REPORT.md) · [录制会话](evidence/run-5KPcjh/events.log)

## EXP-003 — Obstacle Avoidance

开发验收 Scene A 红圆柱正常抓放，Scene B 四物体独立避障抓放，Scene C 无执行授权并从 ERROR 复位。执行中 Stop 确认取消且静止 250 ms，无活动 Action，随后 Reset。成片会话 Scene B 红圆柱及蓝球完成。早期人工会话另有 Scene A 蓝球及 Scene B 红圆柱，开发专项之外的用户操作不作为四物体全部独立回归的证据。[BUGFIX-002](../DEMO-V1-BUGFIX-002/REPORT.md) · [人工会话](evidence/run-847yD8/events.log)

| Scene B 开发用例 | 成功候选 MTC 规划 | Start 至完成 | 放置 XY 误差 | 通过前失败轮数 |
| --- | ---: | ---: | ---: | ---: |
| 红圆柱 | 0.558 s | 17.447 s | 0.154 mm | 2 |
| 蓝圆柱 | 0.528 s | 15.794 s | 0.246 mm | 1 |
| 红球 | 0.415 s | 17.103 s | 0.028 mm | 0 |
| 蓝球 | 0.359 s | 16.006 s | 0.213 mm | 0 |

Scene B 净空 2→1 mm。蓝圆柱感知非目标包络 5→4 mm，红球和蓝圆柱最短逼近 30→10 mm。布局、虚拟搜索余量及夹爪插值详见 BUGFIX-002。正常开发最低验收中 Scene B 三轮和 Scene A 一轮失败均在同次 Prepare 内恢复。BUGFIX-002 全过程记录 58 次非预期规划/审计失败、一次视觉预检失败，另有七次 Scene C 预期拒绝。

用户成片覆盖三项演示。成片未单独验证 Scene B 四目标全量、Stop 或 Scene C 拒绝，这些由开发证据支撑。实机精度和真实夹持均未验收。
