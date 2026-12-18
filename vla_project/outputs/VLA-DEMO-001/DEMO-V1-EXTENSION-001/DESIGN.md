# DEMO-V1-EXTENSION-001 · FAST-TRACK 设计与文件结构

2026-12-06，Asia/Seoul。SYNTHETIC_RENDERED_RGB · MOCK_KINEMATIC_EXECUTION。

## 继承与隔离

沿用 DEMO-V1-STABILITY-001 的 RoArm-M3-S 模型、MTC 抓放、OpenCV、单目中心高度先验、端到端 Action 执行、反馈 FK 以及中文和英文指令。扩展复制项目自有 overlay 源码并单独编译，默认 ROS 域 104，仅本机。原版本独立保存在同级目录。官方 MoveIt、模型和控制器安装通过工作区 underlay 只读使用。

## 场景与控制

- EXP-001 继承两个布局及历史 UI 操作。实验选择和场景选择使用一套服务。切换检查动作空闲、无附着、当前场景一致及新场景下当前姿态无碰撞，同时撤销旧授权。切换只重建场景。
- EXP-002 当前采用两红两蓝和两套布局。ID 01/03 对应红色圆柱，ID 02/04 对应蓝色球。首次由同色轮廓的世界 X 顺序分配。随后通过形状、颜色和上次已验证世界位姿做一对一对应。内侧槽 X=0.223 m、Y=±0.142 m，外侧槽 X=0.200 m、Y=±0.214 m。红色为正 Y，蓝色为负 Y。现有物体尺寸保持。槽位仅通过 RViz Marker 显示。
- EXP-002 一次显式 Start 授权当前队列。每个子任务重新检查时间同步和完整性，执行前再验证场景与真值审计，释放后验证关节反馈 FK 和 Home。每个子任务对尚未执行的准备最多尝试两次。Start 前视觉复核失败可重新准备一次。任何已尝试发出 Action 的失败进入终止流程，需处理现场状态。
- EXP-003 Scene A 保留双物体场景。Scene B 的箱体中心为 (0.246, 0.165, 0.205) m，尺寸 (0.018, 0.024, 0.110) m。Scene C 的箱体中心为 (0.200, 0.200, 0.235) m，尺寸 (0.075, 0.080, 0.170) m。均来自项目配置的世界坐标，箱体底面位于 Z=0.150 m 台面。Scene B 检查相同起终点的关节直线搬运段是否出现箱体接触，同时通过 MTC/OMPL RRTConnect 和独立 FCL 复核实际轨迹。
- 所有非目标物体保持碰撞几何和位姿，筛选器逐阶段检查其 ACM，施加原有 5 mm 视觉非目标包络。障碍物使用已知精确位置。关节和碰撞保持原门限，碰撞采样至多 2 ms，距离采样至多 10 ms，阈值 2 mm，距离查询上限 12 mm。运行时使用控制器反馈和 MTC 状态记录真实运动。

## 文件

- `start.bash`，检查依赖和 ROS 图并启动 RViz 与 Mock。每次运行有独立 `run-*/`。
- `build.bash` 与 `workspace/src/`，项目自有 ROS 包和独立 colcon 编译入口。
- `control.launch.py`，Mock 图拓扑及受管理执行路由。
- `stability001.rviz` 与 `workspace/src/roarm_task_control/src/panel.cpp`，统一 RViz2 配置及 Qt Panel。
- `workspace/src/roarm_task_control/src/manager.cpp`，实验选择、场景一致性、授权、排序、计划和 Mock 运行记录。
- `workspace/src/roarm_task_control/src/{validate,truth_auditor}.cpp`，FCL 逐样本验证、参考路径检查、视觉真值准入。
- `vision/`，合成相机、轮廓检测、定位、附着反馈和图像证据。
- `verify.py` 与 `evidence/`，可重复的最低功能验收、原始日志、校验、汇总。
- `USER-GUIDE.md` 与 `REPORT.md`，操作指南和精确暂停点。

Scene B 将接近最短距离调整为 30 mm，并将释放撤离后的额外返回清空高度从 40 mm 增至 75 mm。原 30 mm 抬升与 30 mm 撤离保持。第二版候选中的实测搬运碰撞（link5 与箱体）被拒绝，另一条获准候选绕行并以原有门限完成。
