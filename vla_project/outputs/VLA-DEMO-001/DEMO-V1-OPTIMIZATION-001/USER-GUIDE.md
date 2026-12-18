# DEMO-V1-OPTIMIZATION-001 操作指南

SYNTHETIC_RENDERED_RGB · MOCK_KINEMATIC_EXECUTION  
本机 RViz2、MoveIt2/MTC 和 ros2_control Mock。场景中的物体约束和释放由 Mock 关节反馈及附着状态验证。

## 启动

```bash
cd ~/roarm_ws
bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-OPTIMIZATION-001/start.bash
```

如工作区尚未编译，先从同一位置运行
`bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-OPTIMIZATION-001/build.bash`。
等待右侧 Task Panel 显示 READY 和 VISION_VALID。左侧查看 Motion Planning Tasks。青色线为真实获准轨迹的 TCP 路径，Start、切换、复位或重规划会清理路径。
正常退出请关闭 RViz 或在启动终端按 Ctrl+C。控制日志和量测写入启动时打印的 Evidence Directory。

## EXP-001 · Vision Pick and Place

1. 选 EXP-001，再选 Scene 01 或 Scene 02。
2. 输入 `Pick and place the red cylinder.` 或 `把蓝色球体放到目标区域。`。
3. 可先用 Detect & Localize 查看两件物体的 XYZ，再用 Parse Command 查看匹配。
4. 点 Prepare Task，等待 SAFE。也可通过 Target Object → Plan Task → Check Safety 选择并筛选轨迹。
5. 查看 MTC Task Solution。点 Start Task，等待 COMPLETED 和 Home Status。
6. 选择另一目标继续，或按 Reset Scene 还原当前布局。

## EXP-002 · Automatic Sorting

1. 选 EXP-002、Scene 01。右侧列出每件物体的编号和 XYZ。RViz 桌面红蓝圆标是独立放置槽。
2. 输入 `Sort all objects by color.`，点 Prepare Task。等待 SAFE。准备过程只完成当前第一件的视觉定位、规划和安全检查。
3. 点 Start Task 一次。每件释放并回 Home 后，用新的 RGB 帧匹配剩余物体，再重新规划和检查。等到 Completed 4 / Remaining 0 / Failed 0。
4. 选 Scene 02，输入 `按颜色分类所有物体。`，重复操作。
5. 要验证队列取消，重新准备并开始，在执行时点 Stop Task。等待 STOPPED 后点 Reset Scene。Reset 会规划并验证返回 Home 的运动，再恢复布局。如果停在附着阶段，Reset 先尝试经过同样安全检查的附着恢复。

## EXP-003 · Obstacle Avoidance

1. 选 EXP-003、Scene A，输入红色圆柱体指令，按 Prepare Task → Start Task，检查放置和 Home。
2. 选 Scene B，输入同样的指令，按 Prepare Task，检查安全通过的 MTC 轨迹、规划耗时、关节 L1 长度、最小采样净空。箱体是使用预设 world 米制坐标注册的 Collision Object。日志审计同一搬运起终点的关节插值参考路径与箱体有接触，再对实际轨迹进行完整碰撞检查。通过后才可按 Start Task。
3. 选 Scene C，同样准备。障碍物覆盖指定放置区。规划或安全检查拒绝时 Start Task 保持禁用。按 Reset Scene 恢复当前默认场景，或在 READY 时切换。
4. 依次切回 EXP-001、EXP-002、EXP-003，检查切换后需要重新准备、Start 未获授权。

计划与审计证据在每次运行的 `task-N/` 下，包括场景 CDR、候选和已选解、距离采样、反馈 FK 和 Action 日志。距离每 ≤10 ms 采样，碰撞每 ≤2 ms 采样，最小净空至少 2 mm，距离查询上限 12 mm。相机中世界 Z 使用当前物体尺寸先验。

红圆柱采用基于夹爪网格与实际 IK 解的抓取中心，Mock 夹爪目标为 0.60 rad。
观察 EXP-001 抬升阶段时，圆柱在两爪中线附近。RViz 提供当前机械臂和场景，
青色轨迹线只显示已通过安全检查的轨迹在控制点处的 TCP 位置。
EXP-002 红、蓝区域各有边框和颜色标识，槽位显示对应的 vision ID。
EXP-003 橙色为静态碰撞箱体，淡黄边框为 DROP 区域。
