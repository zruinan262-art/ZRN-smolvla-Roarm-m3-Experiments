# 环境与保护证据

- Windows 11 Home build 26300.9974，WSL 3.0.5.0，WSLg 1.0.79。
- Ubuntu 22.04.5 LTS，WSL 内核 6.18.58.1-microsoft-standard-WSL2。Python 3.10.12、Codex CLI 0.174.0、Node 24.22.3、npm 11.19.1、Git 2.34.1。Windows 和 WSL PATH 均未发现 Docker。
- i5-12500H、16 逻辑 CPU，7.6 GiB RAM。初始根盘可用 927 GiB，C 7.5 GiB，F 481 GiB。默认沙箱 F 盘只读，专项写入使用限定审批。
- 宿主 NVML 可读，RTX 3050 Ti Laptop GPU，4096 MiB，驱动 591.86。普通沙箱缺 GPU 节点，查询返回 255。快照 0 MiB、0% 和 55 °C，未读到当前计算进程。nvtop 缺失的 memory type / fan speed 数据记为 NOT_SUPPORTED。
- 新环境分为 bootstrap、test-tools、data-tools、kinematics、training-monitor 和 native。系统 Python 与原环境没有依赖安装。四份锁文件为安装解析结果。
- 1312 行的 [前基线](records/baseline-before.txt) 与 [后基线](records/baseline-after.txt) 逐字节相同。包含 ROS2 软件包版本、旧 venv 配置哈希与包版本、通用描述及冻结项目文件哈希、Git HEAD/Tag、模型与数据文件尺寸和纳秒 mtime 及旧清单哈希。模型大权重的保护对比采用文件元数据与固定清单，未全量重算 π0 权重哈希。
