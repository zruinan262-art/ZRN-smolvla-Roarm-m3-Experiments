# 执行与复现

.1 读取 AGENTS、ENVIRONMENT、RUNTIME_SETUP、PROGRESS、NEXT_TASK、DEVELOPMENT、SAFETY、learning_records 索引和权限、SmolVLA 实验及交接档案。专项关键词检索未发现本仓库原有相同 SW-EXT 或 MCP 专项编号。旧任务和本次用户给出的扩展编号各自保留。

.2–.6 安装命令及版本解析见 `scripts/download_wheels.sh`、`download_native.sh`、`download_fallback.sh`、`install_python.sh`、`records/install-python.log` 和锁文件。官方原始软件验证见 `records/public-sources.json` 与 `configs/native-sources.tsv`。测试运行器见 `scripts/run_fixtures.sh` 及 [调用说明](README.md)。

.7 真实 MCP 初始化、发现和调用见 `records/mcp-live-v2.json`。Context7 返回 PyTorch、DuckDB、pytest 和 LeRobot 来源。当前文档结果主要引用上游 main，版本未固定时按分支文档记录。Hugging Face 通过 MCP 查公开仓库概况和文件，通过公开 Hub REST 交叉核对 Revision、许可及文件名。GitHub 连接器固定来源另存 `records/github-connector.json`。CLI scoped 配置及实际协议探针分别保存，无触及原始 Codex 配置。

.8–.10 最终证据见 [验收矩阵](RESULTS.md) 和 [专项归档](records/SW-EXT-SETUP-001.md)。

PlotJuggler 实时窗口通过 `plot_live.sh` 载入明确限定的 Bridge 与 ROS2 parser，连接 `ws://127.0.0.1:18760` 并选择合成主题。WSLg 截图显示六关节树及递增时间轴，桥接器日志记录订阅和退出。离线桥接另用 Node 自带 WebSocket/Zstd 与 Humble CDR 解码验证 10 条消息。
