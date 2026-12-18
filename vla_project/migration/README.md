# VLA-DEV-010 · GPU 环境迁移

## 010.1 审计

| 现有入口 | 复用及证据 |
| --- | --- |
| `install_cloud.sh` → `install_runtime.sh` | 原入口固定源码归档、独立 venv、CUDA wheel 和解析报告。FAST-002 实际安装使用兼容约束及云端解析。新增可选固定版本恢复分支，保留原入口。 |
| `fetch_pi0.py` | 固定 Hub revision、匿名下载、SDK 专用续传缓存、权重大小/SHA256/张量头校验。FAST-003B 在原实例通过。迁移层校验 config 并隔离损坏或异来源文件。 |
| `check_runtime.py` | CUDA 张量实算、原生 BF16、OpenCV、视频与 π0 导入。FAST-002 在原实例通过。 |
| `check_tokenizer.py` | 固定缓存、实际分词及 Waveshare 语言输入检查。 |
| `load_model.py` | 固定源码、配置校验、严格加载、五轮真实基础模型推理。FAST-004 在原实例通过，输入为合成夹具。 |
| `cloud_artifacts.sh` / `project_backup.sh` | 小型项目包、结果和依赖证据包。FAST-005 历史归档校验与恢复通过。小项目包新增迁移清单和入口。 |
| `start_cloud.sh` / `stop_cloud.sh` | 管理回环监听的项目策略进程。真实项目服务依赖审核过的训练权重、归一化统计、相机与动作契约。FAST-004 基础模型独立运行。 |
| QUICK_START / DEPLOYMENT / learning_records | 已有平台、授权、环境和手工检查点。迁移入口增加可搬动的路径、分层清单、状态和离线验证。 |

原始证据在 `outputs/VLA-DEV-004.2/fast-003b/` 和 `fast-20261130/`。前者的 `restored/dependency_locks` 保留基础兼容约束、解析、安装报告与最终版本。清单附带的运行锁逐字取自最终版本表。包版本固定，索引 wheel 内容哈希仍待独立锁定。新增 `poetry-core` 是构建隔离环境的固定项，来自迁移方案，待目标机重建验证。历史记录中原始输出形状是 `[1,50,32]`。六轴动作和实机另行验收。

## 010.2–010.5 恢复和验收

从已恢复项目的 `vla_project` 目录运行。软件配置默认参考 Ubuntu 22.04/x86_64、Python 3.10.12 和 cu126 wheel。显存预检按原生 BF16（SM ≥ 8.0）及至少 16 GiB 空闲。CPU 4 核、RAM 32 GiB、全新盘 40 GiB 是规划值，最低规格尚待测量。历史推理峰值见清单。目标机预先提供兼容 NVIDIA 驱动、Python venv 模块、Git 和含 libsvtav1 的 FFmpeg。

```bash
python3 -B -m migration bootstrap --dry-run --root /absolute/storage
python3 -B -m migration bootstrap --apply --root /absolute/storage
python3 -B -m migration verify --root /absolute/storage --real-gpu
```

默认只规划。实际应用优先复用已验证资源，`--allow-network` 在单独批准的目标机窗口内用于拉取固定 Git、安装固定依赖、匿名下载固定 π0。Tokenizer 使用已授权的 `D-tokenizer.tgz`。缺失时由操作者提供已获批准的缓存归档。任一默认资源位置可用 `--source`、`--python`、`--model`、`--cache`、`--tokenizer-archive`、`--ffmpeg` 覆盖。每组可写资源使用同一个 `--root`；已有缓存、源码和 venv 可以指向原位置复用。

迁移锁按存储根限制并发。失败后以相同参数重跑。源代码先在同级临时 checkout 中拉取和验证，再推到正式路径，重跑可复用已获取 Git 对象。环境安装仅接管本模块创建的专用 venv。损坏的模型正式文件或旧 SCP partial 在启用修复时移到同磁盘 `.quarantine-*`，SDK partial 留在同一个固定模型目录继续。保守预检仍要求有完整模型加 2 GiB 可用空间。回收隔离文件由操作者决定。模型、缓存或 Git 目录同时由其他工具写入时，先结束那些进程。

退出码 0 表示规划成功或 bootstrap 完成，2 表示失败或必需资源缺失，3 表示还有验收项待验证。verify 可在本地校验固定源码、依赖、Tokenizer 和权重。真实 CUDA/BF16、strict 及五轮推理需要 `--real-gpu`。协议检查经真实本地 TCP 回环，策略使用 MOCK；操作系统拒绝套接字时返回待验证状态。真实项目策略通讯待有已审核的训练 checkpoint 后传入 `--policy-config /absolute/reviewed.json`。验收复用项目的策略、服务和 PolicyClient，用合成 RGB 走 TCP 回环，检查响应宽度、有限值和消息契约。长期启动、停止仍走现有 start/stop。

## 010.6 备份与独立恢复

- 小项目代码和学习档案使用 `bash scripts/project_backup.sh /absolute/project.tgz`。在归档目录执行 `sha256sum -c project.tgz.sha256`，再解包到独立目录，那里可以直接执行 bootstrap dry-run。
- 软件锁及实验结果使用 `bash scripts/cloud_artifacts.sh backup ROOT ARCHIVE` 和 `bash scripts/cloud_artifacts.sh restore NEW_ROOT ARCHIVE`。工具检查 SHA256，`NEW_ROOT` 应是尚未创建的独立目录。先筛选自有的 outputs、logs、dependency_locks。
- π0 公开资源按固定 revision、字节数和 SHA256 重取。Tokenizer 保存已获准的 D 归档和 SHA256。训练原始数据、标定、数据划分、归一化统计、自训练权重与 checkpoint 属于长期保留资源，需单独归档并验证恢复。
- 项目包和结果包限已审核的项目内容。凭据留在用户自己的凭据管理设施。

## 后续登记

- 010.7 待完成 · 新目标机的驱动、资源和路径预检。
- 010.8 待完成 · 授权后空盘恢复依赖、固定源码和模型，测量耗时。
- 010.9 待完成 · 授权后测试真实断点续传、重复部署及磁盘预算。
- 010.10 待完成 · CUDA strict、五轮基础模型推理与真实部署证据回传。
- 010.11 待完成 · 研究数据、训练 checkpoint 的独立恢复与真实策略回环通信。
- 010.12 待完成 · 跨平台复验及可选镜像方案评估。

暂停于本地离线验收结束。VLA-DEV-009 为 DEFERRED，VLA-L01.17.6 继续暂停。
