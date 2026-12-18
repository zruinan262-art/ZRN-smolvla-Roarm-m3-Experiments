# 新增版与修改文件

原 DEMO-V1-OPTIMIZATION-001 是只读基线。独立目录内保留完整可编译
overlay 源码与 build.bash、start.bash。相对基线的改动如下。

| 文件 | 改动 |
|---|---|
| vision/catalog.py | 四个独立身份、场景坐标和橙色障碍物配置 |
| vision/mock_camera.py、vision/render.py | 四物体与障碍物渲染，实测附着 FK，统一透视及绿色台面 |
| vision/detect.py、vision/detector_node.py | 实际轮廓标注和完整四类预览准入 |
| workspace/src/roarm_task_control/src/panel.cpp | 四种目标名称，配对显示及布局时间水位 |
| workspace/src/roarm_task_control/src/manager.cpp | 四身份匹配、各色槽位、时效检查、重试状态门控 |
| workspace/src/roarm_task_control/src/validate.cpp、truth_auditor.cpp | 使用 OBJ ID，保留四体碰撞审计 |
| runtime_measure.py、graph.py、verify.py、vision/verify_scene.py | 实测动作、七场景二维与三维对照 |
| start.bash | 独立 ROS 域和按会话隔离的字体目录 |
| DESIGN.md、USER-GUIDE.md、REPORT.md、evidence/、run-*/ | 设计、操作、验收、失败记录、图像和编译日志 |

学习档案、项目档案与当日日志的更新见 evidence/updated-records.txt。
