## DAY-CLOSE-20261205 · 当前记录

| 编号 | 状态 | 来源与范围 |
| --- | --- | --- |
| ACC-001 | 通过 | 用户报告系统启动通过。 |
| ACC-002 | 通过 | 用户报告 RViz 演示界面调整通过。 |
| ACC-003.1–7 | 已完成 | 用户报告 OBS 配置为 1920×1080、30 FPS、NVENC H.264、Hybrid MP4。 |
| ACC-003-ERR-001 | 已恢复 | 用户报告录像保存路径错误，创建目录后恢复正常。具体路径未提供。 |
| ACC-003.8 | USER_VERIFIED | 用户完成 OBS 试录并确认视频播放正常。本轮未取得试录文件。 |
| ACC-004 | COMPLETED | 用户完成红色圆柱体抓放，并报告截图显示 COMPLETED。本轮未取得可对应的截图原件或当次程序日志。 |
| ACC-005 及后续 | 待用户确认 | 剩余功能验收和正式录制归档待完成，整体未验收。 |

用户下一次从 ACC-005 继续验收，亲自正式录制并确认播放，记录本地成片路径。

[当日归档及证据范围](../daily_logs/2026-12-05.md)

---

## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。

恢复后演示使用红蓝圆柱体，终端和录屏展示 30 mm 实际抬升、3 仿真秒及自然下落。下方历史球体命令仅供回查，当前圆柱体入口尚未开发。用户最终亲自操作和录屏。

---

# 当前演示操作目标

提供独立启动与一键启动两个入口，共用同一场景及控制配置。四个窗口为 Gazebo、RViz2、OpenCV 和 Ubuntu 终端。用户逐模块学习，亲自输入指令、切换场景、启停、复位及录屏。使用 OBS Studio，每个视频 1–3 分钟。旧 3–6 分钟候选为 SUPERSEDED。演示入口仍待开发。

# 用户独立操作及录屏设计

## D00 所见的已存在入口

以下为已存在的组件启动命令示例，用于后续讨论，D00 未启动进程。原 Gazebo 与 MoveIt 的默认配置一致，可作无 Demo 功能的教学基线。未来 Demo 需专用 world 和经确认的一致 J6 映射。

```bash
# DEMO-D07 教学基线。终端 1 启动 Gazebo server。
cd ~/gazebo_learning/roarm_m3_sim
scripts/sim.sh

# 终端 2 启动 Gazebo 界面，连接同一个本地 Master。
cd ~/gazebo_learning/roarm_m3_sim
scripts/sim.sh exec gzclient

# 终端 3 启动 MoveIt2 和 RViz。
cd ~/gazebo_learning/roarm_m3_sim
scripts/sim.sh exec ros2 launch "$PWD/launch/roarm_moveit.launch.py" rviz:=true

# 终端 4 查看控制器与相机话题。相机仅在选用带相机 world 后才出现。
cd ~/gazebo_learning/roarm_m3_sim
scripts/sim.sh exec ros2 control list_controllers
scripts/sim.sh exec ros2 topic list
```

## 未来 V1/V2 用户流程

1. 用户打开 Ubuntu 终端，按批准后的 SOP 逐项或统一启动。统一脚本仍展示本地域、world、日志和各模块状态。
2. 用户检查 Gazebo GUI 中两个球静止，RViz 显示模型和规划场景，检查控制器 active 后启动视觉程序。视觉窗应显示红蓝标注、球心、有效时间与失效提示。
3. 用户从任务终端输入中文或英文，查看解析结果，观察 RViz 路径、Gazebo 抓取、实测抬升高度/保持状态及自然落体。V2 面板需显示真实 π0 模型与 Action Chunk 来源。
4. 用户切换红蓝球的指定配置。先发停止，确认无在途目标，重置清旧会话，再确认物体静止和接收新画面。异常停机失败保持锁定；按验收过的流程退出所有本轮组件，从新会话冷启动。
5. 用户亲自启动屏幕录制软件、安排窗口、输入指令、操作和保存视频。Codex 后续提供主要文件、中文注释、已验证命令、状态样例、错误处理及操作验收准备。

录屏候选布局为 Gazebo 占主要区域，RViz 轨迹占次要区域，图像叠加和任务状态位于侧栏或终端。计划 3–6 分钟，每版展示启动状态、红蓝、交换位置、错误指令/停止、重置及实测记录。当前视觉、任务和统一 Demo 启动器均为规划项。
