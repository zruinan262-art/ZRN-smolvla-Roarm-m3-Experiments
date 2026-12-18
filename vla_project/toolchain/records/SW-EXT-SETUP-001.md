# SW-EXT-SETUP-001 · 软件扩展与独立验收

日期 2026-12-09（Asia/Seoul）。工作区 `/home/robotuser/roarm_ws/vla_project/toolchain`。执行 .1–.10，12 项见[验收矩阵](../RESULTS.md)，安装命令和依赖见[实验记录](../EXPERIMENTS.md)与 `configs/*.lock.txt`。

新增 8 项本地软件，各在独立目录。复用已有 GitHub 连接器 1 项。三项 MCP 中两个官方 HTTP 端点与一个既有 GitHub 连接器实际调用成功。独立 GitHub CLI 端点待认证，Context7/HF 的专项 CLI 配置在新会话生效。本轮自动 pytest 3 通过、0 意外失败、1 XFAIL；独立失败探针捕捉到预期退出码 1。

F 盘输出 `/mnt/f/VLA_Resources/Toolchain/outputs/SW-EXT-SETUP-001/`，下载与发行包分别位于 downloads 和 installers，SHA256 清单位于 manifests，验证日志位于 reports。公开软件 wheel 核验使用 PyPI 发布 JSON 的 SHA256，AppImage 对照发布页 SHA256。隔离安装和原系统环境版本对照见[环境档案](../ENVIRONMENTS.md)。未运行实机、Demo V1、模型训练或付费服务。

审计期结束后停止本任务启动的 TensorBoard、应用窗口、ROS2 publisher 和 bridge。实机开发继续停在 M3S-001.2。精确暂停点为 **SW-EXT-SETUP-001.10 / PARTIAL_ACCEPTANCE / PENDING_USER_ACTION**。[待办](../NEXT_TASK.md)
