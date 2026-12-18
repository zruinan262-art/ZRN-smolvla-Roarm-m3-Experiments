# RoArm 软件扩展工具链

从 `~/roarm_ws/vla_project/toolchain` 运行。新解释器与 Linux AppImage 放在 `envs/`。下载、缓存、输出和清单在 `/mnt/f/VLA_Resources/Toolchain/`。示例中的 `OUT` 指事先选定的、可写的独立输出目录。F 盘默认沙箱只读时，应使用获批的归档执行方式。

| 编号 | 入口示例 | 输出及退出规则 |
|---|---|---|
| 环境基线 | `bash scripts/check_environment.sh`、`bash scripts/baseline.sh` | 标准输出，运行失败时退出非零 |
| SW-EXT-029 | `envs/bootstrap/bin/uv --version` | 在独立环境用 `uv venv` 和本地 wheelhouse 安装。完整版本见 `configs/*.lock.txt` |
| SW-EXT-032 | `bash scripts/run_tests.sh "$OUT"` | 语法、JUnit、探针日志。常规测试失败或独立失败探针未返回 1 时入口失败 |
| SW-EXT-034 | `bash scripts/check_gpu.sh`；`envs/native/nvtop/nvtop.AppImage --appimage-extract-and-run --snapshot` | 只读 GPU 查询，使用命令原退出码。沙箱 NVML 可能不可见 |
| SW-EXT-019 | `envs/data-tools/bin/python -B scripts/query_dataset.py "$PARQUET" "$OUT"` | DuckDB 内存数据库，状态与动作统计、时序 SQL、JSON/CSV。完整性有异常则非零 |
| SW-EXT-015 | `DO_NOT_TRACK=1 envs/data-tools/bin/python -B scripts/visualize_dataset.py "$DATASET_ROOT" 0 "$OUT"` | 双相机 RRD、关键帧和对时报告，输入只读；需要已有可写输出目录。可用同环境的 `rerun rrd verify FILE` 验证 |
| SW-EXT-009 | `envs/training-monitor/bin/python -B scripts/check_tensorboard.py "$OUT"` | 独立输出、合成事件、127.0.0.1 HTTP 验收，结束时关闭自有服务。重复运行使用新输出目录 |
| SW-EXT-003 | `bash scripts/check_kinematics.sh "$OUT"` | 通用 M3 URDF 展开副本、FK、有限差分雅可比和历史 FK 匹配，超出阈值非零 |
| SW-EXT-001 | `envs/data-tools/bin/python -B scripts/plot_fixtures.py "$PARQUET" "$OUT"`；`bash scripts/plot_offline.sh "$OUT"`；`bash scripts/check_ros_visualization.sh "$OUT"` | CSV、布局、窗口及桥接验收。ROS2 domain 219，限制为 localhost DDS、合成查询主题，测试完成关闭进程。图形运行需可访问 WSLg |
| MCP-001–003 | `python3 -B scripts/check_mcp.py`；`bash scripts/codex_toolchain.sh mcp list --json` | 第一个入口执行官方端点协议验收，读取 JSON 的每项状态。第二个仅检查 CLI 局部配置 |
| 综合检查 | `bash scripts/check_all.sh "$OUT"` | 环境、语法、pytest、Pinocchio、MCP 协议探针和基线对比。大文件回放与 GUI 使用各自入口 |

所有输入使用公开资源、本地只读归档或合成数据。入口与真实设备控制软件分开。Rerun 中的双摄像头回放来自人类示范。

## Codex MCP

从工作目录执行 `bash scripts/codex_toolchain.sh` 启动新 CLI 会话以加载专项配置。保留用户现有配置，只用进程级 `-c` 加三条不同名目。Context7 只允许文档检索，HF 只允许公开仓库详情。本轮 HF 文件枚举通过匿名协议探针验证。已有 Codex GitHub 连接器继续供本会话公开读取。

如果需要在独立 CLI 使用 GitHub 官方只读端点，由用户准备只读、公有仓库范围凭证并在私有环境提供 `SW_EXT_GITHUB_PUBLIC_TOKEN`，然后运行 `bash scripts/codex_toolchain.sh --github`。配置只存变量名，禁止将值记录到命令历史和日志。启动后先列出工具，再查询固定公开 Revision。现有会话的工具清单在启动时确定。[Codex MCP 文档](https://learn.chatgpt.com/docs/extend/mcp?surface=cli) · [GitHub 官方只读端点](https://github.com/github/github-mcp-server/blob/main/docs/server-configuration.md)
