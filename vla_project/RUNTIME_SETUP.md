# VLA-DEV-002 运行环境恢复说明

## 实测状态

ENV-002 的隔离解释器为 Python 3.10.12，只有 pip 22.0.2 与 setuptools 59.6.0。
此目录的 config/env002-observed-versions.txt 是实测基线。继承 ROS2 的
PYTHONPATH 时 pip check 会报告 ROS2 包缺项，使用 python -I 后隔离检查通过。
磁盘可用约 949 GiB，内存可用约 6.8 GiB。ENV-003 与 ROS2 保持原样。

当前命令环境无法解析 PyPI、PyTorch wheel index 和 Hugging Face。pip 22.0.2
拒绝 --dry-run，pip 25.3 引导下载随后退出 1。自动审批拒绝最小回环权限和

## 在同一环境恢复安装

用 Python 3.10 venv。ENV-002 采用 CPU wheel，云端须有独立的 CUDA venv。
入口从已核对提交生成独立归档构建副本。首次只解析，预检报告可能触发 wheel 下载，
需要先恢复承载机到公开索引的访问及相应授权。

```bash
cd ~/roarm_ws/vla_project
env -u PYTHONPATH -u PYTHONHOME bash scripts/install_runtime.sh local \
  "$HOME/vla_envs/waveshare/bin/python" "$HOME/lerobot_waveshare" /tmp/vla-dev002-local-resolve
```

检查 resolution.json 及下载体积，随后用另一个新工作目录和 --apply 安装。
脚本将解析出的依赖写入 resolved-constraints.txt、安装报告 installed.json 和实际
installed-versions.txt。基础包中的 OpenCV、PyAV、Draccus、pyzmq 由解析器安装，
safetensors 有显式下限。额外包仅选 roarm 与 pi0。候选版本为 torch 2.7.1+cpu、
torchvision 0.22.1+cpu、Transformers 4.48.1、Waveshare 0.1.0 和 roarm-sdk 0.1.0。
云端用 scripts/install_cloud.sh，前两个 wheel 改用 +cu126，extra 只需 pi0。

## 视频与官方数据集

- Jammy 的现有软件源能给出 ffmpeg 候选 7:4.4.2-0ubuntu0.22.04.1。apt-get -s
  install ffmpeg 成功模拟。当前本机无 ffmpeg CLI，候选 libavcodec58 的依赖包含
  libaom3，未列 SVT-AV1。因此必须用实际 `ffmpeg -hide_banner -encoders`
  验证，不能以成功安装 ffmpeg 包判定。
- WAVESHARE 录制直接执行 `ffmpeg ... -vcodec libsvtav1`，见
  lerobot_waveshare/lerobot/common/datasets/video_utils.py:130–176。
  如果 Jammy 包缺该 encoder，使用经核验启用 `--enable-libsvtav1` 的独立 FFmpeg
  构建，把其 bin 目录加到本项目的 PATH。先实际编码一帧检查，仍用项目指定的 PyAV
  读回。仅安装 libsvtav1 共享库不会改变 FFmpeg 的编译选项。
- `scripts.check_runtime` 用 PyAV MPEG-4 编解码证明基础路径，并另外报告系统
  FFmpeg 的 libsvtav1。官方 AV1 视频验收以 `scripts.check_dataset` 为准。
  --images-only 可验收图像、Parquet 与 metadata，视频项仍待完成。
- 数据集入口只写入新 SYNTHETIC_TEST* 目录，创建标记后写入六帧一个 episode。
  项目训练入口拒绝此标记，生产 DatasetAdapter 的 MOCK 拒绝保持有效。

```bash
env -u PYTHONPATH -u PYTHONHOME ~/vla_envs/waveshare/bin/python -B -m scripts.check_runtime
env -u PYTHONPATH -u PYTHONHOME ~/vla_envs/waveshare/bin/python -B -m scripts.check_dataset /tmp/SYNTHETIC_TEST_dev002
env -u PYTHONPATH -u PYTHONHOME ~/vla_envs/waveshare/bin/python -B -m unittest discover -s tests -v
```

## π0 云端交接

- 候选为 `lerobot/pi0_old@8f50aacbe079a026391616cf22453de528f2a873`。
  迁移前单文件大小 14,005,620,648 B（约 13.04 GiB），SHA256
  `229db1ecbab7025e02a6bc7e251dce6ca2a8102351b78ada462d2a5a46440b72`。
  来源是 [固定提交](https://huggingface.co/lerobot/pi0/commit/8f50aacbe079a026391616cf22453de528f2a873)
  和 [迁移 diff 的旧 LFS 指针](https://huggingface.co/lerobot/pi0_old/commit/4e9c58bc6e289f8f3de0ab79373a8fa5f09127f6)。
- [旧配置](https://huggingface.co/lerobot/pi0_old/blob/refs%2Fpr%2F12/config.json)
  提供 type=pi0、内部状态/动作各 32 维、chunk 50、224×224 和 MEAN_STD。
  input_features 与 output_features 都是空字典，没有已绑定相机名、六维/十二维
  数据契约与可验证的机器人统计。训练工厂会从数据元数据注入它们。直接推理必须先
  准备匹配实际模型与训练分布的配置和有效统计，当前 adapter 的严格检查会拒绝裸配置。
- 源码 P/modeling_pi0.py:251 指定 google/paligemma-3b-pt-224。其文件受使用条款
  门控。预先准备授权的 tokenizer 缓存，仅获取 tokenizer 相关文件。真实权重键和
  正式统计量尚未检查。见 [Google 模型卡](https://huggingface.co/google/paligemma-3b-pt-224)。
- scripts/fetch_pi0.py 默认只获取 config.json。完整下载需独立授权后使用
  --download-weights，并校验固定大小和 SHA256。磁盘规划至少留 30 GiB 给依赖、
  权重和缓存；如同时保留下载副本或输出训练 checkpoint 需增加。GPU 显存以
  24 GiB 级作为待测的推理起点，Expert 微调按 24–48 GiB 级估算。这些是规划值，
  不代表能在指定卡上运行。还需实测权重驻留、缓存、首次加载峰值及训练吞吐，
  确认 CUDA 驱动、BF16、相机输入、有效统计量、时延和计费时数。
- scripts/start_cloud.sh 使用独立 CUDA venv 与 cloud_pi0.json 启动回环服务。
  每次尝试使用固定 checkpoint revision。本轮未进入云端租用或全量下载。

## VLA-DEV-002.2 · 长期授权后复验


## SBX-005 · DAY-01 恢复

权限、网络与系统包结果见 [学习档案](../learning_records/PERMISSIONS.md#sbx-007--day-01-权限归档)。Ubuntu 的 FFmpeg 4.4.2 提供 libaom-av1。Waveshare 固定提交的官方写入入口调用 libsvtav1，本次使用 imageio-ffmpeg 0.8.2 wheel 所带的独立 FFmpeg 9.0.2，已实测 libsvtav1 单帧编码。对数据写入与验收命令，应将该独立二进制放在项目运行的 PATH 前方。

固定 revision 的 π0 小配置已存入 [归档配置](config/pi0-pre-migration-config.json)，权重大小与 LFS SHA256 通过固定 revision 的 Hub API 核对。归档配置中输入与输出特征为空。真实 π0 阶段须准备有效相机和关节特征、训练分布统计及授权 tokenizer 缓存，并经单独授权获取权重。

以下命令在 `~/roarm_ws/vla_project` 运行。恢复时指定新的临时工作目录，先省略 `--apply` 预检解析，再在另一个新工作目录用 `--apply` 安装。版本约束文件针对 ENV-002 的 CPU 组合，云端 CUDA 使用独立环境。

```bash
env -u PYTHONPATH -u PYTHONHOME PIP_CACHE_DIR=/tmp/vla-pip-cache \
  PIP_CONSTRAINT="$PWD/config/env002-dev002-versions.txt" \
  bash scripts/install_runtime.sh local "$HOME/vla_envs/waveshare/bin/python" \
  "$HOME/lerobot_waveshare" /tmp/vla-dev002-local-replay
```

本次通过以下相对符号链接接入 wheel 附带的 FFmpeg。恢复同版本时如目标不存在，可重建该链接。

```bash
ln -s ../lib/python3.10/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2 \
  "$HOME/vla_envs/waveshare/bin/ffmpeg"
export PATH="$HOME/vla_envs/waveshare/bin:$PATH"
```

## VID-007 · FFmpeg 项目优先级

| 编号 | 安装位置与版本 | 用途 |
| --- | --- | --- |
| FFMPEG-001 | `/usr/bin/{ffmpeg,ffprobe}`，Ubuntu 4.4.2-0ubuntu0.22.04.1 | 系统使用。默认模式的 ffprobe 来源 |
| FFMPEG-002 | `~/vla_tools/ffmpeg`，John Van Sickle 7.0.2 | 历史试验，缺 libsvtav1，保留闲置 |
| FFMPEG-003 | `~/vla_tools/ffmpeg_btbn/bin`，BtbN N-129398-gbfce5ca571-20261129 | 独立备用，含同版本 ffprobe |
| FFMPEG-004 | `~/vla_envs/waveshare/bin/ffmpeg` → imageio-ffmpeg 0.8.2 的 wheel 二进制 n9.0.2-17-g2a571b6068-20260930 | 项目主用 |

把 `bash scripts/with_ffmpeg.sh auto` 放在项目命令前。启动器核验 libsvtav1，主用不可用时才选 BtbN，两者均不可用时退出 2。显式 `env002`、`btbn` 用于诊断，`system` 选择系统工具。恢复主用时使用本文件上节的相对符号链接和 ENV-002 版本锁。云端 `cloud` 模式显式指定 `VLA_FFMPEG_BIN_DIR`。这些设置只影响子进程。

PyAV 17.1.0 实测链接 libavcodec 62.28.101、libavformat 62.12.101、libavutil 60.26.101。PyAV 可见 libsvtav1，libdav1d 实际读回旧数据集的 6 帧，MPEG-4 往返实测通过。Waveshare 编码仍通过 PATH 中的外部 FFmpeg 命令。

## VLA-DEV-003 · PaliGemma tokenizer 专用缓存

官方 `PI0Policy` 用模型 ID 调用 `AutoTokenizer.from_pretrained("google/paligemma-3b-pt-224")`。公开元数据为 manual gate，当前核实的 revision 为 `35e4f46485b4d07967e7e9935bc3786aad50687c`。本轮匿名 HEAD HTTP 401，尚未验证授权快照的实际离线加载。用户先登录浏览器，在模型卡阅读并接受 Gemma 使用条件，申请访问并等待批准，随后创建仅有该 gated repo 读取权限的 token。不要把 token 复制到对话、代码、配置或命令参数。以下操作在用户私有终端及项目专用缓存中运行，交互输入不回显，token 只存在于子 shell 环境。

快速 tokenizer 的候选最小集合为 tokenizer.json 与 tokenizer_config.json。保留仓库中的 special_tokens_map.json、added_tokens.json 和 config.json 以处理特殊 token 与配置回退，另保留 tokenizer.model 供 SentencePiece 路径使用。真实最小集合待授权后离线缩减验证。以下只请求六个确切文件。

```bash
export HF_HOME="$VLA_CLOUD_ROOT/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"
(
  set -e
  revision=35e4f46485b4d07967e7e9935bc3786aad50687c
  read -rs -p 'Hugging Face read token: ' HF_TOKEN
  printf '\n'
  export HF_TOKEN
  hf download google/paligemma-3b-pt-224 tokenizer.json tokenizer_config.json \
    special_tokens_map.json added_tokens.json config.json tokenizer.model \
    --revision "$revision" --cache-dir "$HF_HUB_CACHE"
  unset HF_TOKEN
  # 固定官方入口所用的 main 缓存引用，仅在该项目的专用缓存中设置。
  refs="$HF_HUB_CACHE/models--google--paligemma-3b-pt-224/refs"
  mkdir -p "$refs"
  printf '%s' "$revision" > "$refs/main"
)
"$VLA_CLOUD_ROOT/venv/bin/python" -B -m scripts.check_pi0 --storage "$VLA_CLOUD_ROOT" --require-ready
```

[Google 模型页](https://huggingface.co/google/paligemma-3b-pt-224) · [Hugging Face 门控访问](https://huggingface.co/docs/hub/main/en/models-gated)

## VLA-DEV-003.8–003.9 · 固定下载和验证入口

本机单一目标为 `vla_project/models/pi0_old_8f50aac`，当前为空。仅在获得独立大型下载授权后，于 vla_project 执行下列命令。公开固定 revision 使用无凭据下载。关闭 Xet 和旧加速器，沿用 Hub HTTP Range 的 .incomplete 缓存，断点重试用相同路径和命令。服务器 Range 行为和实际中断恢复留到授权后的真实传输验收。目录锁防止并发下载。完整文件通过官方哈希检查后直接复用，损坏时阻止覆盖，由用户决定隔离。输出 weight-inventory.json，包含各张量名称、形状、保存 dtype 和实际计时。

```bash
PY="$HOME/vla_envs/waveshare/bin/python"
env -u PYTHONPATH -u PYTHONHOME HF_HUB_DISABLE_XET=1 HF_HUB_ENABLE_HF_TRANSFER=0 \
  "$PY" -B -m scripts.fetch_pi0 models/pi0_old_8f50aac --download-weights
"$PY" -B -m scripts.fetch_pi0 models/pi0_old_8f50aac --verify-only
```

已有上一节 PaliGemma 授权流程。用户登录模型卡申请访问并在安全设置创建只读细粒度 token，允许本账号有权访问的公开 gated repo。对于本机，将上一节的 HF_HOME 指向 `$PWD/models/tokenizer_cache`，HF_HUB_CACHE 指向 `$HF_HOME/hub`。只在独立私有终端使用上一节不回显的 read 命令。下载六个文件后执行：

```bash
"$HOME/vla_envs/waveshare/bin/python" -B -m scripts.check_tokenizer models/tokenizer_cache/hub
```

检查器只读固定快照，离线输出中文“抓取蓝色方块并放入托盘。”和英文“Pick up the blue block and place it in the tray.”的 token IDs/解码输出。两文件候选在隔离临时目录验证，和完整候选逐句比对。两个样例通过也仅表明这些样例等价；正式运行保留完整 tokenizer 文件。用户未准备缓存前无实际 PaliGemma token 输出。

## MAN-003–005 最新状态

完整固定 π0 单文件已由用户授权，目标仍为 models/pi0_old_8f50aac。使用同目录缓存和同一 revision 续传。实际字节和验收状态记录于 [项目实验](EXPERIMENTS.md)。用 `--verify-only` 对现有文件读取元数据并流式 SHA256，无 CUDA 调用。输出可重定向到 weight-verification.json，含各 dtype 的张量数、元素数和逐张量形状。此处的元素总量是序列化张量元素，不能据此推断可训练参数量。

本机已配置的 Hugging Face 认证由 SDK whoami 独立确认成功，PaliGemma 文件 HEAD HTTP 403。当前无需重新登录或申请。获批以后仅下载六文件，通过 `check_tokenizer` 离线验证 “抓取红色积木。” 和 “Pick up the red block.”。官方模型输入需保留整句、追加换行、右向 padding 到 48。脚本另外验证显式截断，官方 prepare_language 并未打开静默截断。双语编码并不证明模型能执行中文指令。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）


本节取代上文的六文件候选下载和历史门控流程。现有 SDK 认证可直接用于固定 revision 的两个文件。下载指定 cache_dir 为项目 `models/tokenizer_cache/hub`，现有认证由 SDK 处理。固定 snapshot 下载后将 `refs/main` 指向 `35e4f46485b4d07967e7e9935bc3786aad50687c`，以便官方按仓库 ID 离线加载。下载固定提交的两个文件并记录校验数据后设置该引用。保留 blobs 和 snapshots 相对链接。

从 `vla_project` 运行：

```bash
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONPATH="$HOME/lerobot_waveshare" \
  "$HOME/vla_envs/waveshare/bin/python" -B -m scripts.check_tokenizer models/tokenizer_cache/hub
```

入口只读验证两文件、实际类、四句、padding、截断诊断，并以轻量对象调用固定源码 prepare_language。缓存恢复见 [部署](DEPLOYMENT.md)。
