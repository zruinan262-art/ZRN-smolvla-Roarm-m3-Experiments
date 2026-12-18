# OFFICIAL-009-B.7-CLOSE · 2026-12-04

COMPLETED / USER_VERIFIED。用户原话见 USER-FEEDBACK.md，最新独立运行 run-JU7cby。
两轮完整抓放 task-7、task-9，均 Action=4、MoveIt=1、手臂 7 成功、夹爪 3 成功，
home_ok=true、放置后球体无附着、最小净空均 5.39405 mm。反馈 FK 抬升分别
30.010291、30.007777 mm，撤离均 30.010624 mm，XY 偏差均 11.339244 mm。

events.log 证实五按钮。task-1 执行中取消已接受，MTC=5/MoveIt=-7，
控制器取消 0/0，静止核验 250 ms 后 STOPPED。reset-2 MTC=6/MoveIt=-6，
重试 reset-3 MTC=4/MoveIt=1，READY。task-5 MTC=6/MoveIt=-4，控制器
等待超时，随后 reset-6 恢复 READY；首个成功轮之后 reset-8 同样恢复 READY。
失败终态未被计入成功；未见未允许碰撞的记录。时间和场景快照见原始副本及 audit.jsonl。
采集时用户原进程仍在运行；本次归档为独立快照。
