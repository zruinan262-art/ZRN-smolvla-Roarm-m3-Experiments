# 系统架构

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

| 层 | 工作方式与入口 |
| --- | --- |
| 合成相机 | 用场景目录及 Mock 关节反馈生成 512 × 352 RGB，同时发布 CameraInfo 和 TF。[相机](../DEMO-V1-FINAL-REFINEMENT-001/vision/mock_camera.py) · [场景目录](../DEMO-V1-FINAL-REFINEMENT-001/vision/catalog.py) |
| 检测与定位 | OpenCV 用颜色和轮廓识别红蓝球体及圆柱体。定位以标定矩阵反投影轮廓中心，与已知中心高度平面求交，转换到世界坐标。[检测](../DEMO-V1-FINAL-REFINEMENT-001/vision/detector_node.py) · [定位](../DEMO-V1-FINAL-REFINEMENT-001/vision/localizer.py) |
| 交互与任务 | RViz OPT-010 面板提交受支持的规则指令。任务管理器将匹配目标写入规划场景，MTC 规划逼近、闭爪、抬升、搬运、放置、退让和返回 Home。[控制包](../DEMO-V1-FINAL-REFINEMENT-001/workspace/src/roarm_task_control/) |
| 审计与执行 | 按关节约束、碰撞、净空、规划场景一致性及新鲜视觉进行审计。通过后才授权私有 Mock action。Stop 取消并等待静止，Reset 验证复位与视觉恢复。[启动定义](../DEMO-V1-FINAL-REFINEMENT-001/control.launch.py) |
| 图像展示 | BUGFIX-001 无损 PNG 保留原始 header，同一时间戳和 frame ID 才成对展示，450 ms 门限拦截过期数据。[传输](../DEMO-V1-FINAL-REFINEMENT-001/vision/image_transport.py) |

官方及第三方底座保存在仓库 [机器人包](../../../../src/roarm_main/) 和 [外部依赖源码](../../../../src/roarm_else/) 中。自有演示代码位于最终运行目录的工作空间覆盖层和 vision 目录。历史官方原版运行见 [OFFICIAL-FIRST-001](../OFFICIAL-FIRST-001/REPORT.md)。
