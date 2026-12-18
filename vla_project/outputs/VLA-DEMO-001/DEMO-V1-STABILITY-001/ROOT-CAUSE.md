# 放置偏差与 Action 故障

OFFICIAL-009-ERR-XY-001 的四个冻结报告值为 27.545、18.294、33.714、27.545 mm。OFFICIAL-014 十轮的 FK 和 CDR 将问题进一步定位到放置 IK。名义目标与生成目标一致。规划下放端点与实测到达一致。释放时序、附着和 Mock 更新的差异不足以解释 9.741–32.193 mm 的 XY 偏差。

历史 GeneratePlacePose 的目标按物体中心定义，ComputeIK 使用项目默认抓取框架，未消费其输出的附着物体框架。十轮中框架差异预测的 XY 分量为 9.789–28.516 mm。历史所求解抓取框架本身也有 4.259–21.014 mm 的 XY 残差和最高 41.009° 的总旋转差。IKFast 官方代码类型 0x56000007 为 TranslationDirection5D，约束 TCP 位置与轴方向，轴向转角决定偏心附着产生的实际物体中心。

初次局部修订按 ComputeIK 的接口接入物体框架。run-JNxA0r/task-1/candidate_1.txt 仍记录 16.720 mm 左右的计划 XY 残差。该轮释放夹爪返回状态 6、stalled=true、reached_goal=false，MTC 状态 6、MoveIt −4。失败没有释放位姿。观测到此前 ROS 时间倒退警告，是否直接导致夹爪异常为 UNKNOWN。

OFFICIAL-009-UI-002 的控制器成功比上层提前返回 RUNNING 晚约 1.134 s。OFFICIAL-009-B 的一例在接受目标约 1.524 s 后触发 1.522682 s 上限并取消，控制器随后报告完成。另一次日志中的上层超时戳比接受戳早约 0.138 s，时序异常限制了 ROS 墙钟推断。详见 evidence/historical-timeouts.log。既有 2.5 s 裕量、MoveIt 时长监控及 120 s 单调时钟执行截止保持有效。

run-Z72not 的第一版有限迭代没有产生完整方案。run-b6IZAC 的逐次残差把原因缩小到两个条件。使用精确竖直工具轴后，中心迭代可以在三步内得到低于 0.25 mm 的端点。若按零容差直接回验 IKFast 的某些返回值，关节限位检查会拒绝这些端点。最终版只接受能够在 10 µrad 内截回合法模型限位的数值解，随后重算 FK 并执行完整碰撞筛选。

run-pVCYdc 的配对圆柱与球体复验确认了实际偏差改善。两个规划筛选及全部 8+3 控制器 Action 均通过，相同模型下两次 COMPLETED Reset 均到 home。第一条连续验证在 F05b 进入 Start 前成功阻止无效定位授权。原日志、图像和准备 CDR 保留，当前继续核对定位帧的具体状态。

本轮观测记录同时保存 system_ns、ros_ns 和 monotonic_ns。evidence/clock-audit.json 在成功轮也测得系统时钟相对单调时钟的后退跳变，例如 run-pVCYdc/task-3 约 −1915.452 ms，run-0S0cCe/task-2 约 −1930.255 ms。后退跳变会使单看 ROS/系统日志的时间差失真。它和单次夹爪 stall 的直接因果关系仍为 UNKNOWN。新的执行故障闭锁使用单调截止，并继续要求确定 Action 终态与静止回验。
