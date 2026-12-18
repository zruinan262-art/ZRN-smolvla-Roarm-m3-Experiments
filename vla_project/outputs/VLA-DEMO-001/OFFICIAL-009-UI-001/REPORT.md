# VLA-DEMO-001 / OFFICIAL-009-UI-001 · 2026-12-03

OFFICIAL-009-UI-001.1–.7 完成开发和本机测试，.8 等待用户独立验收。
采用 RViz Qt Panel、独立任务管理节点、现有 MTC 与安全筛选、单 MoveGroup、
本机 Mock、独立证据目录和冻结 FK 验收。普通执行入口通过代理拒绝或设为无服务，
私有 ROS 路由没有 DDS 身份授权。本轮没有降低 OFFICIAL-009-A 的筛选门限。

## 证据入口

- [架构和执行隔离](DESIGN.md)
- [T01–T14 与三轮数据](EXPERIMENTS.md)
- [问题及处理](ERRORS.md)
- [用户命令及操作](USER-GUIDE.md)
- [源码构建](REPRODUCE.md)
- [最近用户运行的程序验收](USER-BASELINE.md)

实际运行包括隔离 colcon 构建、域 91 的真实按钮试验、域 92 三轮开发复验、
域 93 发布构建回归及真实 Stop Task 点击。详细退出码见 exit-codes.log 与
各会话 interface-test-exits.log。关闭窗口的实际异常另记，不写成任务失败。
启动入口及测试命令不依赖 rg。独立验证者须亲自操作，状态未登记 USER_VERIFIED。

OFFICIAL-009.1–.6 保持 COMPLETED。本轮不覆盖官方、冻结配置和历史轨迹。
OFFICIAL-009-B 不运行，GPU_PAUSED_BY_USER。放置精度偏差继续独立跟踪。

最终布局移除可选 Views 停靠窗格，为任务指标预留空间。域 94 仅启动截图，
未提交任务。最终界面证据 RoArm-Task-Control.png，实际执行结束图像位于
tests-runs/official009-ui-run-Tye0xa/cycle-1-completed.png，取消结果图像为
同目录 stop-confirmed.png。域 92 的实际关窗关闭了启动组；域 94 的截图会话
经本轮专属 launch SIGINT 后清空。域 91–94 最终无本轮节点。
