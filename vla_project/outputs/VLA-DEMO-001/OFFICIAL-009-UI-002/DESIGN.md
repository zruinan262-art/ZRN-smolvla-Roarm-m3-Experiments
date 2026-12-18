# OFFICIAL-009-UI-002.1–.3 · 统一目标选择

启动一个 MoveGroup、一个 task_manager、一套原 ROS 2 control FakeSystem 和一个
RViz2。原机器人描述、SRDF、IKFast、控制器配置和 MTC 执行路径来自已有安装。
使用独立 ROS 域 96 和工作区 overlay。圆柱和球体历史工程作为只读基线。

Target Object 通过两个 Trigger 服务提交请求。管理器的状态消息是界面唯一的
目标确认来源，下拉框在活动状态、PLANNED、SAFE、COMPLETED、STOPPED 和 ERROR
均锁定。可从 READY 请求选择。服务端再次验证状态、控制器和活跃 Action，
并用 250 ms 间隔快照检查静止与场景一致，确认进入切换前没有附着物。若初始
关节位姿未回 home/夹爪闭合，则走原筛选重置路径，整个切换保持 SWITCHING。

切换先清空旧任务、候选和执行授权，再提交一个 PlanningScene diff，删除旧 object，
按对应尺寸替换同 ID，并恢复基准 ACM。控制器复核后，只有通过场景中几何、初始位姿、
附着和 ACM 检查才发布目标类型与新 scene_version、恢复 READY。切换失败时由
ERROR 阻断任务；Reset Scene 从上次已验证目标恢复。复位也增加场景版本。
任务规划时保存 target.txt、plan-start.cdr，筛选和执行校验目标类型、版本、
完整场景快照和当前关节状态。截图文件是实际 RViz 画面，开发驱动通过面板对应的
ROS 服务提交自动验证。

两类目标共用相同安全采样门限。附着体支撑净空由实际几何求得：球体用半径，
圆柱用沿 world Z 的旋转投影。抬升和撤离使用运行反馈 FK。继续保留关于 XY 放置
偏差、Reset 偶发超时、异常关停和 DDS 权限隔离的原问题。
