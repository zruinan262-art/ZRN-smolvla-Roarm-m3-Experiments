# DEMO-V1-STABILITY-001 · 工程验证

2026-12-04，Asia/Seoul。从 OFFICIAL-014.8 COMPLETED / DEVELOPMENT_VERIFIED 与 DAY-CLOSE-20261204-PM 恢复。开发使用独立工作区和 ROS 域 102。GPU_PAUSED_BY_USER。保留历史用户验收状态。

## 基线与精度

OFFICIAL-010 至 OFFICIAL-014 冻结清单共 8,295 项通过，下午收尾清单 67 项通过。OFFICIAL-009 关闭档案校验通过，009.7-PREP 活动文档的 12 个历史字节前缀独立复核。原始十轮放置 XY 平均 16.686542 mm，最大 32.193374 mm。视觉定位平均 0.536439 mm，最大 1.212868 mm。历史最小感知包络净空 4.73784 mm。

问题定位在放置 IK 框架和 TranslationDirection5D 未指定的轴向旋转。新生成器只利用视觉规划场景中的附着变换及 FK，按实际旋转更新 TCP 平移。数值收敛后验证关节限位、姿态和碰撞，再继承常规 MTC 及真值筛选。原门限保持 2 mm，非目标感知包络 5 mm。

六个配对用例的放置 XY 平均从 17.147195 mm 降至 0.167193 mm，最大从 32.193374 mm 降至 0.231939 mm。六轮每轮均通过 8 个手臂和 3 个夹爪 Action、MTC 4、MoveIt 1。详细坐标、误差、FK 和动作见 EXPERIMENTS.md、TRANSFORM-AUDIT.md 与各原始会话。

## 控制、Reset 和关停

运行时记录观测到系统时钟相对单调时钟倒退约 1.9 秒。保留 2.5 秒控制器监控裕量和单调执行截止，未确认终态、活动 Action 或静止时闭锁。历史原因链与本轮夹爪中止见 ROOT-CAUSE.md。

S01–S18 回归 18/18。两个停止案例的 250 ms 反馈最大关节差均为 0 rad。COMPLETED、STOPPED、SAFE、ERROR 及已附着 Reset 均有实测。故意缺图导致 Reset 的 ERROR 并拒绝 Start。附着 Reset 最终只输入一次 Reset，等待 3 次相机同步响应，回到 READY。最终专用相机 TF 通道保留 S04 缺失路径拒绝。

五次独立冷启动均 READY。Python 相机、检测器与定位器各五次均退出 0。RViz 五次退出 −6，MoveGroup 五次退出 −11，五次事后 ROS 图均空。MoveGroup 堆栈落在 TrajectoryExecutionManager 和 rclcpp CallbackGroup 析构中。RViz 详细触发原因保持未确定。回归和开发会话的进程退出均如实计入各自日志。

## 状态与入口

启动命令为 cd ~/roarm_ws && bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-STABILITY-001/start.bash。该入口用于合成视觉与 Mock 运动。用户最终验收、真实相机、真实物理夹持、FRICTION-001、Gazebo、Demo V2 与 π0 推理维持延期或未启动状态。

## 正式压力结果与暂停点

冻结 55 项配置。run-YpeTvV 在同一 ROS 会话执行 T01–T07，全部通过。T08 规划成功后在 Start 复核处命中 STALE_VISION，旧授权失效且无执行 Action。T09–T20 NOT_RUN。已完成七轮平均放置偏差 0.171391 mm，最大 0.222894 mm。最小净空为感知 3.890370 mm、独立真值 4.961910 mm。七轮均在原 2 mm、2 ms/10 ms 和 FK 30±1 mm 门限内。七次轮间 Reset 均通过。

未达到 20/20。停在 DEMO-V1-STABILITY-001.7 BLOCKED / STALE_VISION_BEFORE_MOTION，.6 关停问题保留。完成本轮已有证据的 .8 归档。无新的用户验收结果。域 102 事后图空，服务端不可读时活动目标状态为 UNKNOWN。
