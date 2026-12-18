# 只读环境盘点

VLA-001-02，2026-11-29。

Ubuntu 22.04.5 LTS (jammy)，Python 3.10.12，pip 22.0.2，ROS2 Humble。i5-12500H，x86_64，WSL 可见 16 个逻辑 CPU。内存 7.6 GiB、可用 6.5 GiB，Swap 2.0 GiB。工作区文件系统 /dev/sdd，1007G 总容量、已用 6.5G、可用 950G，该值属于 Linux 文件系统。

nvidia-smi 和 --version 均因 NVML 被系统阻止而退出 255。/dev/dxg 在本进程中不可见，WSL 的 libcuda.so.1 和 nvidia-smi 文件存在。GPU 型号、显存、驱动版本、CUDA 支持上限及 PyTorch CUDA 可用性本次未验证。历史档记录 RTX 3050 Ti Laptop 4 GB。

当前 PATH 未找到 nvcc、conda、mamba、micromamba、uv。常见 Conda 安装路径与工作区 .venv、venv 未发现，CONDA_PREFIX 和 VIRTUAL_ENV 为空。当前 Python 可定位 venv，未发现 ensurepip、torch、lerobot、transformers、accelerate、datasets、safetensors。其他位置或解释器待核实。

ROS2 Humble 使用 Python 3.10。本项目先在 VLA-002 验证版本矩阵，LeRobot/VLA 使用独立环境，ROS2 Python 环境继续保留。

[原始命令与输出](EXPERIMENTS.md)

## VLA-002.2 静态兼容性记录

Python >=3.10、torch>=2.2.1、torchvision>=0.21.0、opencv-python>=4.9.0，roarm extra 为 roarm-sdk==0.1.0。最低版本声明不等于可直接组合的 wheel 矩阵。VLA-003 建立隔离环境，先核对 Python、匹配的 torch/torchvision 和实际 GPU/CUDA，保留 ROS2 Python 3.10。

## VLA-002.2-2 远程证据与历史版本核对

上游 v0.3.3 声明 Python >=3.10，torch>=2.2.1,<2.8.0，torchvision>=0.21.0,<0.23.0，并有 torchcodec 及 SmolVLA extra。独立环境仍须解析配套 wheels 与编解码依赖。HF main 的 0.7.1 和 Python >=3.12 来源是用户远程快照；不以浮动 main 为安装目标。见 [v0.3.3 元数据](https://github.com/huggingface/lerobot/blob/v0.3.3/pyproject.toml#L55-L114)。

## VLA-003.1 至 VLA-003.3 版本及环境锁定

ENV-002 为 `~/vla_envs/waveshare`，ENV-003 为 `~/vla_envs/smolvla`。标准 venv 已验证隔离，均为 Python 3.10.12 和 pip 22.0.2。上游 tag v0.3.3 固定为 b883328e6c95681ca90a18b102e4ae5e1f91e2bf；Waveshare 固定为 39be85cdae8652aff83336e45f18e65693721f92。GPU RTX 3050 Ti Laptop，4096 MiB，驱动 591.86，驱动显示 CUDA 13.1，运行时尚未验收。

上游 Python >=3.10、torch>=2.2.1,<2.8.0、torchvision>=0.21.0,<0.23.0、torchcodec>=0.2.1,<0.6.0、transformers>=4.50.3,<4.52.0。Waveshare Python >=3.10、torch>=2.2.1、torchvision>=0.21.0、roarm-sdk==0.1.0（roarm extra）。

### VLA-003.4 候选安装命令

以下为 2026-11-29 留存的历史候选命令。DAY-01 起 VLA-003.4 暂停。恢复 VLA-003.4 时先做依赖解析，核对 pip 的 dry-run 报告及下载体积；通过后才执行安装。禁止 sudo pip。PyTorch 官方 CUDA 12.6 wheel 组合为 torch 2.7.1 和 torchvision 0.22.1。两边直依赖范围检查已通过，完整解析未验证。TorchCodec 0.4.0 与 PyTorch 2.7 配对，FFmpeg 动态库兼容性待实测。本机未找到 ffmpeg CLI；ldconfig 显示 libavcodec.so.58 和 libavformat.so.58。

```bash
W="$HOME/vla_envs/waveshare/bin/python"
S="$HOME/vla_envs/smolvla/bin/python"
BUILD_ROOT=$(mktemp -d /tmp/vla-build.XXXXXXXX)
mkdir "$BUILD_ROOT/waveshare" "$BUILD_ROOT/smolvla"
git -C "$HOME/lerobot_waveshare" archive 39be85cdae8652aff83336e45f18e65693721f92 | tar -x -C "$BUILD_ROOT/waveshare"
git -C "$HOME/lerobot_v033" archive b883328e6c95681ca90a18b102e4ae5e1f91e2bf | tar -x -C "$BUILD_ROOT/smolvla"
for p in "$W" "$S"; do
    "$p" -I -m pip --no-cache-dir install --index-url https://download.pytorch.org/whl/cu126 torch==2.7.1 torchvision==0.22.1
done
"$W" -I -m pip --no-cache-dir install "$BUILD_ROOT/waveshare[roarm]" 'torch==2.7.1+cu126' 'torchvision==0.22.1+cu126'
"$S" -I -m pip --no-cache-dir install "$BUILD_ROOT/smolvla[smolvla]" 'torch==2.7.1+cu126' 'torchvision==0.22.1+cu126' 'torchcodec==0.4.0' 'transformers==4.51.3'
```

源码目录在实际安装时应使用独立构建副本，避免本地构建写入原克隆。首条预检可加 --dry-run 和 --report；pip 解析可能下载大 wheel，故本批没有运行网络解析。后续核对 pip check、CUDA 张量及解码，所有离线样本关闭 Hub/W&B 上传。

参考 [PyTorch 官方配对](https://pytorch.org/get-started/previous-versions/#v271) 和 [TorchCodec 版本表](https://github.com/meta-pytorch/torchcodec/tree/v0.5.0#installing-torchcodec)。

## 2026-11-29 基线复验

ENV-002 与 ENV-003 的 Python 3.10.12、pip 22.0.2 及隔离路径已复验。版本号 0.1.0 和 v0.3.3 指固定源码，框架待安装。当日 GPU 结果沿用 VLA-003.2。ROS2 Humble 及 roarm_driver 安装前缀复验通过。依赖与 CUDA 运行验收留在 VLA-003.4。见 [日报](daily_logs/2026-11-29.md)。

## DAY-01 环境边界

保留 ROS2 Humble、ENV-002、ENV-003 及全部官方源码。两 venv 的 Python 3.10.12 已复验，均未发现 torch、transformers、lerobot、peft。现有路径名称沿用。π0 的依赖约束见 [DAY-01](daily_logs/2026-11-30.md)。云端框架、运行版本、CUDA、显存、吞吐及租用时数待验证。15 天 GPU 租赁累计上限为 200000 KRW。

## VLA-SEL-005 最小环境候选

保留 ROS2、ENV-002 及 ENV-003。ENV-002 使用 Python 3.10、固定 Waveshare 提交的独立构建副本、CPU torch/torchvision 与 [roarm] extra。录制视频需 FFmpeg CLI 和 libsvtav1。云端另用 Python 3.10 环境、配套 CUDA torch/torchvision 和 [pi0] extra，默认 PyAV 解码。CUDA/BF16、Transformers 与旧模型键、编码器和供应商镜像均待验收。命令、证据和恢复条件见 [DAY-01](daily_logs/2026-11-30.md#vla-sel-005-waveshare-first)。

## VLA-DEV-001 · DAY-01 工程框架

ENV-002 的只读预检为 Python 3.10.12。torch、torchvision、transformers、safetensors、lerobot、cv2、roarm_sdk、zmq、av 均未发现，FFmpeg CLI 未发现。标准库 MOCK 可运行。保留 VLA-003.4 历史安装方案与暂停状态，后续分阶段验收。见 [开发索引](DEVELOPMENT.md)。

## VLA-DEV-002 · DAY-01

ENV-002 使用 CPU profile，云端使用独立 CUDA profile。隔离 pip check 通过；命令网络 DNS 失败和 pip 25.3 引导失败阻塞正式解析和安装。FFmpeg 安装权限被自动审批拒绝。见 [运行环境恢复说明](RUNTIME_SETUP.md)。

## VLA-DEV-002.2 · 长期授权后复验

长期安装授权已归档。ENV-002 的隔离 pip check 通过，实测版本仍为 pip 22.0.2 与 setuptools 59.6.0。公共索引和额外审批受限，VLA-003.4 继续暂停。详见 [运行环境](RUNTIME_SETUP.md)。

## VLA-DEV-002.7 · ENV-002 当前依赖快照

Python 3.10.12、pip 25.3、setuptools 84.2.1、wheel 0.48.0、torch 2.7.1+cpu、torchvision 0.22.1+cpu、Transformers 4.48.1、LeRobot 0.1.0、RoArm SDK 0.1.0、pytest 9.2.0。完整 133 项版本见 [ENV-002 版本锁](config/env002-dev002-versions.txt)。官方源码 HEAD 与干净工作树复验通过，ENV-003 仍为 pip 22.0.2 和 setuptools 59.6.0。

## VID-007 与 VLA-DEV-003 · 环境分工

ENV-002 使用上一轮实装的 133 项版本锁，验收数据保留。FFMPEG-004 的相对符号链接和当前目标已复验，ffprobe 默认来自 FFMPEG-001。FFMPEG-003 可通过项目级临时 PATH 回退，四套版本各自保留。ENV-003 为 pip 22.0.2、setuptools 59.6.0。独立 CUDA 组合与目录规划见 [部署](DEPLOYMENT.md)。

## VLA-DEV-003.8 与 004.1

ENV-002 保持 CPU wheel 与原版本锁；本轮未安装依赖。模型根目录所在磁盘约 1.01 TB 可用。云端独立 cu126 环境待租用授权，CUDA/BF16 尚未验证。

## DAY-01 · MAN-001 与 VLA-DEV-006


## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）

ENV-002 Transformers 4.48.1 的 GemmaTokenizerFast 通过离线验收，pip check 退出 0。ENV-003 版本清单仍为 pip 22.0.2、setuptools 59.6.0。工程回归使用临时 HF_HOME 处理默认 datasets 缓存只读。固定 Waveshare 与上游 LeRobot 提交及 ROS2 跟踪源码保护通过。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

现用 Vast.ai 63306158，用户报告检测 RTX 4090 24564 MiB、64.1 GB RAM、90 GB 容器盘。云端 /workspace/roarm-vla 和独立 Python 3.10 venv 为候选路径，须实测挂载、可写与保留范围。固定 torch 2.7.1+cu126、torchvision 0.22.1+cu126、Transformers 4.48.1、Waveshare 0.1.0。ENV-001/002/003 与 ROS2 本轮无安装和变更。

004.2 正式执行授权已登记。云端仍待核对累计时长后启动，没有本轮新增 Ubuntu、驱动、PyTorch、BF16 或 venv 实测数据。先前 004.1 版本为用户报告。

## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

云端固定环境实测 Python 3.10.12（独立 venv）、torch 2.7.1+cu126、torchvision 0.22.1+cu126、Transformers 4.48.1、LeRobot 0.1.0、PyTorch CUDA 12.6，RTX 4090 compute capability 8.9。roarm-sdk 未安装于现有 cloud π0 extra。本轮无硬件调用。四份安装报告见恢复归档。

## DAY-01 收尾 · CLOSE-001–006

DAY-01 保存点为已回传的四份依赖锁与现场环境日志。实例环境磁盘按停机保留方案处理，停机后工作目录、固定权重及缓存可读性仍待下一次正常启动确认。路径和命令见 [QUICK_START](QUICK_START.md)。
