# 代码复盘学习索引

以下八项均为待复盘，依序展开。既有课程和未完成暂停点继续保留。

| 索引 | 目标及关键知识点 | 阅读顺序 | 历史编号 |
| --- | --- | --- | --- |
| REVIEW-001 | 复盘 WSL、Git/GitHub、ROS 2 环境与覆盖层 | [环境](03_ENVIRONMENT.md) → [启动脚本](../DEMO-V1-FINAL-REFINEMENT-001/start.bash) | CP-001、HUM-028.8.2.4.3 |
| REVIEW-002 | 理解关节链、URDF、TF、FK、5D IK | [URDF](../../../../src/roarm_main/roarm_moveit/config/roarm_m3/roarm_m3.urdf.xacro) → [FK](../DEMO-V1-FINAL-REFINEMENT-001/vision/feedback_fk.py) → [IK](../../../../src/roarm_main/roarm_moveit_ikfast_plugins/src/roarm_m3_hand_ikfast_solver.cpp) | CP-001、OFFICIAL-FIRST-001 |
| REVIEW-003 | 读懂 MoveIt 2、MTC 阶段树和 Home 路径 | [SRDF](../../../../src/roarm_main/roarm_moveit/config/roarm_m3/roarm_m3.srdf) → [任务源码](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/src/pick_place_task.cpp) | OFFICIAL-FIRST-001、EXP-001 |
| REVIEW-004 | 复盘 Gazebo 接触、夹持、摩擦及物理验证缺口 | [物理备忘](../../../demo/physics/README.md) → [场景源码](../../../demo/physics/scene.py) | PHASE-02、FRICTION-001 |
| REVIEW-005 | 理解相机内参、轮廓识别、同帧 TF 和反投影 | [相机](../DEMO-V1-FINAL-REFINEMENT-001/vision/camera.py) → [识别](../DEMO-V1-FINAL-REFINEMENT-001/vision/detect.py) → [定位](../DEMO-V1-FINAL-REFINEMENT-001/vision/localizer.py) | VIS-001、DEMO-V1-VISUAL-CONSISTENCY-001、BUGFIX-001 |
| REVIEW-006 | 理解 Qt/RViz、规则解析和任务状态机 | [面板](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/src/panel.cpp) → [解析](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/src/task_command.hpp) → [管理器](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/src/manager.cpp) | OPT-010、EXP-001、EXP-002 |
| REVIEW-007 | 复盘避障、碰撞、净空、授权和恢复 | [场景](../DEMO-V1-FINAL-REFINEMENT-001/vision/catalog.py) → [审计](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/src/validate.cpp) → [回归](../DEMO-V1-BUGFIX-002/REPORT.md) | EXP-003、BUGFIX-001、BUGFIX-002 |
| REVIEW-008 | 将日志、画面和软件版本对应到报告 | [验收脚本](../DEMO-V1-FINAL-REFINEMENT-001/verify.py) → [结果](04_EXPERIMENT_RESULTS.md) → [视频](07_VIDEO_MANIFEST.md) | DEMO-V1-BUGFIX-002、CLOSE-001、CLOSE-002 |

[原学习索引](../../../../learning_records/INDEX.md) · [原暂停点](../../../../learning_records/NEXT_TASK.md)
