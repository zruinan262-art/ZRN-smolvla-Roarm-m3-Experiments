# 软件验收矩阵

测试编号以专项节号和软件编号共同定位。F 输出简称为 `outputs/SW-EXT-SETUP-001/`。

| 编号 | 工具及版本 | 安装前 → 安装后 | 位置及验收 | 待办 |
|---|---|---|---|---|
| SW-EXT-029 | uv 0.13.13 | 无 → 新装 | `envs/bootstrap/bin/uv`。测试环境安装 idna 3.21，四环境锁及 pip check 通过 | — |
| SW-EXT-032 | pytest 9.2.0 | ENV-002 历史已有 → 独立新装实例 | `envs/test-tools/bin/python -m pytest`。3 通过、1 预期失败、常规退出 0。独立失败探针退出 1。证据 `pytest/` | — |
| SW-EXT-034 | nvtop 3.4.0 | 无 → 新装 | `envs/native/nvtop/nvtop.AppImage`。宿主快照成功，RTX 3050 Ti Laptop GPU 4096 MiB，0 MiB 已用、0%、55 °C、空进程列表。证据 `gpu/` | 部分驱动字段 NOT_SUPPORTED |
| SW-EXT-019 | DuckDB 1.5.6 | 无 → 新装 | `envs/data-tools`，72 Episode、27,418 帧、state/action 6D，逐轴统计和时序。证据 `duckdb/` | — |
| SW-EXT-015 | Rerun 0.28.2 | 无 → 新装 | `envs/data-tools/bin/rerun`。Episode 0 每路 473 帧，完整 RRD 15,384,331 B，验证重开成功。证据 `rerun/` | GUI 在默认渲染遇 R32Float，Vulkan 回退已读取文件但 WSLg 连接重置。GUI 待确认 |
| SW-EXT-009 | TensorBoard 2.22.0 | 无 → 新装 | `envs/training-monitor/bin/tensorboard`。五组 SYNTHETIC_TEST 各 16 步，事件及 HTTP 200 通过，进程关闭。证据 `tensorboard/` | — |
| SW-EXT-003 | Pinocchio 3.8.0 | 无 → 新装 | `envs/kinematics`，PyPI `pin`。6 DOF，0 mimic，固定关节及夹爪定义已列。FK 最大差 8.88e−16，LOCAL 雅可比差 9.24e−11。证据 `pinocchio/` | 仅通用 M3 URDF |
| SW-EXT-001 | PlotJuggler 3.17.2 + Humble bridge 1.0.0 | 无 → 新装 | `envs/native/{plotjuggler,bridge}`。WSLg 显示合成与原记录 CSV 及布局。Domain 219 ROS2 bridge 收到并解码 10 个六维有序合成 JointState。GUI 已订阅同一主题，显示六关节及推进中的时间轴。证据 `plotjuggler/` | — |
| SW-EXT-027 | usbipd-win | Windows PATH 和服务均未发现 → 待管理员安装 | Windows 11/WSL2 版本已核实。推荐安装 Release v5.3.0。证据 `environment/windows-host.txt` | 管理员安装并只读枚举 |
| MCP-001 | GitHub | 已有 Codex 连接器 → 复用 | 公开仓库、文件和固定 Revision 调用成功。独立官方 CLI endpoint 401。证据 `mcp/github-connector.json` | 独立 CLI 公共只读认证 |
| MCP-002 | Context7 | 本地 CLI 未配置 → 专项启动器 | 官方 HTTP CONNECTED / TOOLS_DISCOVERED / TOOL_CALL_VERIFIED，四库文档已返回。证据 `mcp/mcp-live-v2.json` | 新 CLI 会话加载配置 |
| MCP-003 | Hugging Face | 本地 CLI 未配置 → 专项启动器 | 官方 HTTP CONNECTED / TOOLS_DISCOVERED / TOOL_CALL_VERIFIED。三个公开资源、文件列表、许可和 Revision。证据 `mcp/`、`environment/public-sources.json` | 新 CLI 会话加载配置 |

历史数据指标全部一致。DuckDB 的 null/NaN/Inf 和时序异常均为 0，20 Hz 相邻时间间隔最大浮点偏差约 3.05 µs。Rerun 两路视频与 Parquet 对时最大偏差 0.763 µs。旧环境前后基线 1312 行一致。
