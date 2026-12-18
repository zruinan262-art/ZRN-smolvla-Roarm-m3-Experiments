# 收尾实验核验 · KST 2026-12-03 夜间至 12-04 凌晨

- OFFICIAL-009-UI-001.8-FINAL-CLOSE，RsD3qV：五按钮有证据。task-1 抬升
  30.010291 mm、撤离 30.010624 mm、最小净空 5.39405 mm、MTC 4/1、
  home_ok=true。task-3 执行中取消 5/-7，250 ms 静止且无活动目标。
  reset-4 等待手臂控制器超时，MTC 6/-4，reset-5 重试恢复 READY。
  第二轮完整成功仍缺，保留 EVIDENCE_INCOMPLETE。
- OFFICIAL-009-B-FAST-TRACK-001：首个配置 25 个姿态在抓取 IK 阶段失败。
  球体虚拟抓取框架局部 Z 改为 -15 mm。四次完整 Mock 均 4/1、home_ok=true、无附着，
  最小净空 5.39405 mm，抬升 30.007285–30.010291 mm、撤离 30.010624 mm，
  XY 11.339244 mm。run-81fadF/task-5 中断退出 143，保留并用 run-HO4Ap6 补足。
  run-WrKRFi 停止后初窗未静止，限时复查修订后 run-RphewR 取消及重置成功。
- OFFICIAL-009-B.7-CLOSE，JU7cby：保留“验收完成，下一步”。五按钮、两轮完整
  抓放、取消、静止及恢复有独立证据。task-7 与 task-9 抬升 30.010291 和
  30.007777 mm，撤离均 30.010624 mm，净空 5.39405 mm，MTC 4/1，home_ok=true。
  reset-2 超时、task-5 执行超时及重试恢复保留。COMPLETED / USER_VERIFIED。
- OFFICIAL-009-UI-002-FAST-TRACK-001：初编译 BoundedVector 赋值问题退出 2，
  改用初始化列表。run-4Yso15 在 T04 控制器等待超时，失败保留。独立 Mock 入口
  改用 2.5 s 有限等待裕量，保留时长监控和安全门限。TjmxOE 四轮 Cylinder /
  Sphere 交替成功，T01–T14 通过。净空 2.38632–5.39405 mm，抬升
  30.007662–30.010339 mm，撤离 30.010624–30.010806 mm，四轮 4/1、home_ok=true。
  快速切换 10 次仅受理 1 次。用户随后明确跳过 .5，独立状态 USER_ACCEPTANCE_SKIPPED_BY_USER。
- OFFICIAL-010-FAST-TRACK-001：run-G7Xv0v 与 run-TDEnFS 的回 home 净空不足，
  均拒绝执行。恢复放置 X=0.200 m，并在既有精确 30 mm 撤离后增加独立
  40 mm 回程引导段。run-adfpt7 反向连续第二次附着被拒，调整目标与台面合法接触
  许可到附着前零位移边界，抬升后关闭。非目标 ACM 和采样门限保持。run-lbImGV
  四轮单目标通过，T05 试跑候选全拒保留。全拒后回 READY，可原地重新规划。
  run-r7gUdl 双顺序通过，随后重置夹爪中止；另发现已释放物体颜色丢失。
  以同位姿恢复颜色后，run-5olUFr 的 T05–T12 全通过。
  八轮 4/1、8 臂/3 爪全成功、home_ok=true、无附着。最小净空
  2.65868–5.39703 mm，抬升 30.010217–30.010306 mm，撤离
  30.010624–30.010721 mm。非目标不动；双物体末态水平间距
  0.379158 与 0.378888 m。T07 非目标蓝球与 link5 离线碰撞被拒且未发目标；
  T09 取消后第二静止窗口 0 rad，T10 重置恢复双物体，T12 唯一 ID 无错误附着。

详细证据入口见 SUMMARY.md 的对应实验目录及本目录 evidence-index.txt。
