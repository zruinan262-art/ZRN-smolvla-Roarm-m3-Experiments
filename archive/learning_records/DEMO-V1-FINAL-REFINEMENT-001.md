## DEMO-V1-FINAL-REFINEMENT-001 / OPT-010 · FINAL-UI-LAYOUT · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

保存 RViz 最终默认比例，扩大任务树名称列，完成六行控制按钮与状态区布局。
默认左、中、右实测 420/822/540 px。保留原视觉、规划和安全逻辑。
完成三实验切换和 EXP-001 蓝球抓放冒烟，复核授权、停止、复位与 ROS 图清理。
开发验收 DEVELOPMENT_VERIFIED。精确暂停点为
PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。

[交付报告](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)

## DEMO-V1-FINAL-REFINEMENT-001 / OPT-008–009 · 2026-12-07

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

OPT-008 将 RViz 左栏由 599 px 缩到 300 px，中央场景由 633 px 增到
932 px。右侧保持 550 px，双预览保持 247 × 170。Qt 超宽内容通过滚动
视口访问，分隔条可拖动，重启恢复布局。视觉及安全授权冒烟通过。
本地版本归档范围为当前版源码、脚本、配置和本轮专属档案。
暂停点为 PENDING_USER_ACCEPTANCE，等待最终人工验收及视频录制。

## 学习记录

Qt 序列化宽度只有在 Dock 和子控件的最小尺寸允许时才会生效。
配置单独修改时实际最窄为 528 px。将必要的左侧控件置于滚动视口后，
原控件的尺寸要求不会继续撑大整个 Dock。启动时先确定窗口大小，再
分配左右 Dock 尺寸。布局调整与球体 FK 补偿、J6 标定及碰撞门限独立。

[设计、操作和证据索引](../../vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/REPORT.md)
