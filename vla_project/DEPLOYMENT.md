# 推理与部署

待完成。按离线推理、单臂、双臂独立或交替、协作推进。每次登记模型、设备、控制边界、延迟、停止机制及结果。

## VLA-002.2 静态兼容性记录

控制入口为 lerobot/scripts/control_robot.py，训练入口为 train.py，环境评估入口为 eval.py。先验离线动作字段、形状、单位和时间行为。真实硬件开始前确认显式限幅、急停与授权。

## VLA-002.2-2 远程证据与历史版本核对

离线读回后验收单臂六维、关节顺序、绝对角度单位、动作步数和执行频率，再决定薄桥接或单臂适配器移植。双臂控制和硬件仍需独立验收与授权。

## VLA-DEV-002 · DAY-01

云端新增 install_cloud.sh、fetch_pi0.py、start_cloud.sh，需独立 CUDA venv。权重使用固定历史 revision，启动继续绑定 127.0.0.1。部署计划及资源估算见 [运行环境说明](RUNTIME_SETUP.md)。

## VLA-DEV-003.3 与 003.6 · 云端目录和回环推理

独立 x86_64 Linux Python 3.10 venv。PyTorch 2.7.1+cu126、torchvision 0.22.1+cu126 的 cp310 wheel 已核对索引。预选 Transformers 4.48.1、固定 Waveshare 0.1.0、PyAV 17.1.0、带 libsvtav1 的 FFmpeg。CUDA 12.6 ABI 的宿主 NVIDIA 驱动、原生 BF16、实际兼容包组合和显存峰值在云端验证。ENV-002 CPU 锁保持独立。

```bash
export VLA_CLOUD_ROOT=/workspace/roarm-vla
mkdir -p "$VLA_CLOUD_ROOT"/{cache/huggingface,models,datasets,outputs,checkpoints,locks}
python3.10 -m venv "$VLA_CLOUD_ROOT/venv"
PY="$VLA_CLOUD_ROOT/venv/bin/python"
bash scripts/install_cloud.sh "$PY" "$HOME/lerobot_waveshare" /tmp/vla-cu126-resolve
# 核对报告后，在一个新目录执行同一命令并追加 --apply。
# 保存 resolved-constraints.txt 和 installed-versions.txt 至 locks/，恢复时用 PIP_CONSTRAINT。
# 独立 FFmpeg 准备好后，将它的 bin 目录写入 VLA_FFMPEG_BIN_DIR。
bash scripts/with_ffmpeg.sh cloud "$PY" -B -m scripts.check_runtime --profile cloud-cuda
bash scripts/cloud_gpu.sh
# 可使用 watch -n 1 bash scripts/cloud_gpu.sh 观察加载峰值与空闲显存。
```

在云端私有配置中填写已审阅的 checkpoint 路径和绑定，保留 models 为输入、datasets 为只读训练数据、outputs 和 checkpoints 为结果。给固定权重和缓存单独留至少 30 GiB 空闲。首次模型检查在云端用 `python -B -m scripts.load_model --config /绝对路径/config.json --device cuda --preflight`，严格加载及一次合成 RGB 推理用同一命令的 `--smoke`。服务用 `bash scripts/start_cloud.sh "$PY" /绝对路径/config.json`，固定 127.0.0.1:8765（端口可在配置中设置）。该命令在缺 checkpoint 时明确退出 2。

现有协议为 4 字节大端长度加 UTF-8 JSON，version=1，上限 16 MiB。操作为 reset、predict、close。predict 输入 session、递增 seq、Unix timestamp、task、6 或 12 维 observation.state、相机键到 HWC uint8 RGB base64 帧的映射。响应为 ok 和带 source、unit、semantics、session、seq、timestamp、ttl、values 的 action，失败返回 error。服务拒绝过期、重复序号及未知会话；客户端拒绝标识不符或 TTL 过期响应。TCP 超时不会中断已在运行的 GPU 算子，迟到响应不能用于本地执行。客户端时钟与云端时钟同步、经授权的私有转发及断线清理属于 VLA-DEV-004 远程验收。

[PyTorch CUDA 12.6 wheel 索引](https://download.pytorch.org/whl/cu126/)

## VLA-DEV-003.7 · 下载和费用预案

固定 checkpoint 元数据来自 Hub 已归档 LFS 指针。先执行 readiness，获得下载和租用的明确授权后才运行 `python -B -m scripts.fetch_pi0 "$VLA_CLOUD_ROOT/models/pi0_old_8f50aac" --download-weights`。脚本按固定 revision 下载，通过大小和流式 SHA256 双重核验。保留该目录下 Hugging Face 的 .cache 以便同 revision 重试部分下载。若完成文件哈希不符，隔离损坏文件并复查来源，再用原固定 revision 重试。仅在哈希核对通过后进行权重键/形状和真实运行验收。14.0 GB 原始文件在持续 10–50 MB/s 下约 5–24 分钟，实测吞吐未知。

- 供应商公开参考价。Runpod Secure Cloud RTX 4090 24 GB $0.89/小时，L40S 48 GB $1.09/小时。优先评估 L40S 48 GB 的首次加载，24 GB 作为优化后候选。显存容量可行性仍须测量。[Runpod 公开价格依据](https://www.runpod.io/articles/guides/ai-server-cost) · [L40S 型号页](https://www.runpod.io/gpu-models/l40s)
- 计划估算。首轮预留 2–4 小时用于安装、下载、模型检查和冒烟。按规划汇率 1 USD = 1500 KRW 计算，RTX 4090 约 2670–5340 KRW，L40S 约 3270–6540 KRW。为 GPU 计算项估计，未计持久盘、税费和汇率变动。
- 尚未核验实际可用区、供应量、账户报价、附加费用和首次加载耗时。租用前核验这些值并明确停机时间。项目累计预算上限 200000 KRW，本轮支出 0 KRW。

## VLA-DEV-004.1–004.4 · 有时限的 Runpod 方案

2026-11-30 公开费率核对。优先 1 张 L40S 48 GB，目录列示 16 vCPU/94 GB RAM，Secure Cloud 公开参考 $1.09/h。备用 1 张 RTX 4090 24 GB，目录列示 6 vCPU/41 GB RAM，Secure Cloud 公开参考 $0.89/h。具体机房、GPU 库存、实例报价、Ubuntu 22.04/CUDA≥12.6 模板 ID 和实测网络速度须于下单前确认。10–50 MB/s 仅作为下载估算，14 GB 约 5–24 分钟。部署后先用小型公共文件测基础下载速度并记录实际权重下载吞吐。

建议 20 GB 容器盘及 100 GB /workspace 卷，不创建额外网络卷。公开运行盘 $0.10/GB/月，普通卷停止后 $0.20/GB/月，另选网络卷 $0.07/GB/月（<1 TB）。按 730 h/月和规划汇率 1500 KRW/USD，运行 GPU 加两块盘的 2–4 小时估算 L40S 约 3320–6640 KRW，4090 约 2720–5440 KRW，未计税和汇率变化。建议首次 2 小时检查点、最长 4 小时和 事前确认 7500 KRW 单次上限，累计上限不变 200000 KRW。GPU 停机释放卡，保留卷继续收费且重启时可能无卡。

待用户授权并核对控制台实际报价后才执行以下模板。模板 ID 必须实际核实，授权包括最多 4 小时后的自动停止。

```bash
runpodctl pod create --name roarm-vla-pi0 --cloud-type SECURE \
  --gpu-id "NVIDIA L40S" --gpu-count 1 --min-cuda-version 12.6 \
  --template-id "<经核实的 Ubuntu 22.04 模板 ID>" \
  --container-disk-in-gb 20 --volume-in-gb 100 --volume-mount-path /workspace \
  --ports 22/tcp --stop-after 4h
```

云端根目录 `/workspace/roarm-vla`。创建 `environments models datasets checkpoints outputs logs dependency_locks cache`，Python 3.10 venv 位于 environments/pi0-cu126。固定 cu126 两个 wheel，按已归档 CPU 锁约束通用依赖，CUDA 专用依赖以解析报告单独锁定。运行 `scripts/install_cloud.sh` 先解析再安装；然后 `python -I -m pip check`、`df -h /workspace`、`scripts/cloud_gpu.sh`、`scripts.check_runtime --profile cloud-cuda`。记录驱动、CUDA、BF16 实算、FFmpeg libsvtav1 和 PyAV 往返。

完整权重用固定 revision 下载、核对 SHA256、保存全张量清单后，首先审阅配置和真实训练统计。若原始权重无匹配的 RoArm 6 维统计、顺序或相机绑定，暂停部署验收。严格加载记录墙钟、GPU 峰值和空闲显存；判定缺失键、多余键、形状和 dtype，及统计有限、标准差为正。真实推理使用一张授权可用离线 RGB，分别输入中文和英文指令、六维状态。每个试验先 reset，再从同一离线观测取整段官方队列，记录实际 n_action_steps×6、所有元素有限、墙钟与 CUDA 同步后的峰值。先热身，拟重复五次，记录首轮、各次及中位延迟。十二维仅在拥有匹配权重、相机、统计和关节顺序时独立验收。模型输出仅存日志。


每次实际记录实例 ID/型号、区域、UTC 开始/结束、秒数、GPU/盘/其他费用、币种、折算汇率、累计和剩余预算、归档 SHA256、停止/删除时间和残留资源。当前无实例，无当前费用，供货与实际速率未验证。

[Runpod 公开费率](https://www.runpod.io/pricing) · [GPU 配置目录](https://www.runpod.io/gpu-models) · [Pods 与存储](https://www.runpod.io/product/cloud-gpus) · [停止后 GPU 与卷行为](https://docs.runpod.io/pods/troubleshooting/zero-gpus) · [Runpod CLI](https://docs.runpod.io/runpodctl/reference/runpodctl-remove-pods)

## 当前方案 · VLA-DEV-004.1 AutoDL（2026-11-30）

Runpod 章节保留历史备选。当前采用 AutoDL，未登录价格控制台或创建付费实例。以实时报价单和可用机房为准。优先单张 RTX A6000 48 GB、RTX 6000 Ada 48 GB 或 L40S 48 GB。RTX 4090 24 GB 仅作为首次推理备选，A100 80 GB 为实测训练显存不足时的备选。候选规格不代表 AutoDL 库存。首次计划 2–4 小时，累计预算 200000 KRW。估算采用控制台 GPU 元/小时 × 上机时长，加付费盘和其他费用，再按当时结算汇率折算。未核实报价前不填写实际费用。首轮建议检查 50 GB 免费数据盘及可扩容条件，14 GB 权重加 venv、缓存、验证输出应留至少 30 GiB 自由空间。保存训练 checkpoint 时重新估算容量。付费扩容可能在关机后继续计费，超过释放期限实例数据会清空，关机和释放分别按授权执行。

授权后选有兼容 NVIDIA 驱动的 Ubuntu 镜像，建立独立 Python 3.10 venv，固定 torch 2.7.1+cu126 和 torchvision 0.22.1+cu126。不复制本地 CPU venv。以 AutoDL 实际数据盘根目录为准：

```bash
export VLA_CLOUD_ROOT=/root/autodl-tmp/roarm-vla
mkdir -p "$VLA_CLOUD_ROOT"/{environments,models,datasets,checkpoints,outputs,logs,dependency_locks,cache}
python3.10 -m venv "$VLA_CLOUD_ROOT/environments/pi0-cu126"
PY="$VLA_CLOUD_ROOT/environments/pi0-cu126/bin/python"
# 控制台获准后运行。已核实固定 Waveshare 源码应位于 SOURCE。
bash scripts/install_cloud.sh "$PY" "$SOURCE" /tmp/vla-autodl-resolve
# 核对解析报告后另用新目录及 --apply，保存 resolved-constraints.txt 和 installed-versions.txt。
"$PY" -I -m pip check
bash scripts/cloud_gpu.sh
bash scripts/with_ffmpeg.sh cloud "$PY" -B -m scripts.check_runtime --profile cloud-cuda
bash scripts/start_cloud.sh "$PY" /绝对路径/已审阅云端配置.json
```



结果用 `bash scripts/cloud_artifacts.sh backup "$VLA_CLOUD_ROOT" /目标/结果.tgz`，仅归档 outputs、logs、dependency_locks。确保这些目录没有凭据及原始数据。通过 AutoDL SSH/SCP 拉回 tgz 与 .sha256，在新的目录用 `cloud_artifacts.sh restore` 校验后恢复。必要 checkpoint 单列，不默认打包。记录开始结束时间、实际计费、盘费、累计和剩余；确认归档已读后按授权关机/释放，再核对控制台残留收费资源。

来源：https://www.autodl.com/docs/quick_start/ ，https://www.autodl.com/docs/local_disk/ ，https://www.autodl.com/docs/instance_data/ ，https://www.autodl.com/docs/down/ ，https://autodl.com/docs/price/

## VLA-DEV-007 · 协议和备份

AutoDL 入口和独立 CUDA 部署方式沿用。版本 1 JSON/TCP 增加 predict_chunk 与 health，客户端和服务端使用同一次项目快照，只监听回环。严格模型加载与真实延迟未验。

A 类为自有源码、配置和档案，B 类为官方提交索引和版本锁。用 project_backup.sh 在本机白名单归档，cloud_artifacts.sh restore 验 SHA256 后恢复至新目录。核对源码、配置和锁，再按固定官方 commit 重建环境。C 类 π0 权重临时保留原文件及 weight-verification.json，完整复制至少要 14,005,620,648 B 加上余量和清单。D 类数据集、结果与视频按实际容量独立登记，E 类获批 tokenizer 只保存必要文件，禁止包含凭据缓存。大文件不进 Git。未来完整备份先核对目标设备路径、剩余容量和用户授权，再核对 SHA256、读取元数据及试恢复。本轮不写外接设备。

## VLA-DEV-003.9 · 审核通过后恢复（2026-11-30）

本机完成固定 π0 的 Tokenizer 文件清单与离线恢复演练。复用固定 Waveshare 源码提交、项目源码与配置、依赖版本锁、已验收的 π0 单文件及其验收清单，以及下列缓存。训练数据、六维动作绑定与有效统计来源按后续任务独立核对。

- Tokenizer 仓库 `google/paligemma-3b-pt-224`，revision `35e4f46485b4d07967e7e9935bc3786aad50687c`。
- 在 `HF_HUB_CACHE` 根下保留对应 `models--google--paligemma-3b-pt-224` 的两个 blob、固定 snapshot 的两个相对符号链接和 `refs/main`。对应文件仅 tokenizer.json、tokenizer_config.json。
- 打包时保留相对链接。白名单限定该 snapshot 和两个实际 blob，再纳入 refs/main。检查归档清单，单独计算归档 SHA256。凭据和整个 HF_HOME 均排除。
- 将归档解包到云端项目的数据盘缓存根。核对归档 SHA256、文件 SHA256 与 ref 内容，再用云端 Python、固定 Waveshare PYTHONPATH、HF_HUB_OFFLINE=1 和 TRANSFORMERS_OFFLINE=1 运行 `python -B -m scripts.check_tokenizer "$HF_HUB_CACHE"`。正式进程也设置相同 HF_HUB_CACHE，使官方仓库 ID 解析到固定 snapshot。
- 本机恢复并复验退出 0。云端环境、CUDA、严格加载及实际任务能力待验证。AutoDL 租用暂缓，本轮支出 0 KRW。

文件哈希见 [实验档案](EXPERIMENTS.md)。

## VLA-DEV-008.4 · AutoDL 首次执行清单（VLA-DEV-004.2 起）

以下命令用于获准后的 AutoDL 实例。先在 004.1 确认 GPU、预算、实例与期限、允许的文件传输和离线网络方案。使用前节定义的 `VLA_CLOUD_ROOT`、`PY` 和 `SOURCE`，从项目目录执行。数据盘预留安装及权重空间，并核对系统 RAM 或 cgroup 限额，原始构造会先在 CPU 上建立模块，显存规格无法替代主存检查。命令日志包含退出码时使用 Bash 的 `pipefail`，避免 tee 掩盖失败。

### 1. GPU、驱动、依赖与 BF16

```bash
set -euo pipefail
git -C "$SOURCE" rev-parse HEAD
git -C "$SOURCE" status --porcelain
"$PY" -I -c 'import sys; assert sys.version_info[:2] == (3,10) and sys.prefix != sys.base_prefix'
df -h "$VLA_CLOUD_ROOT"
free -h
bash scripts/install_cloud.sh "$PY" "$SOURCE" /tmp/vla-autodl-resolve
# 确认解析报告后用新的目录应用，从此目录复制三份解析/版本文件到 dependency_locks。
bash scripts/install_cloud.sh "$PY" "$SOURCE" /tmp/vla-autodl-install --apply
"$PY" -I -m pip check
nvidia-smi | tee "$VLA_CLOUD_ROOT/logs/driver.log"
bash scripts/cloud_gpu.sh | tee "$VLA_CLOUD_ROOT/logs/gpu.csv"
export VLA_FFMPEG_BIN_DIR=/已核对的含libsvtav1目录
export HF_HOME="$VLA_CLOUD_ROOT/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"
export HF_DATASETS_CACHE="$HF_HOME/datasets"
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled
PYTHONPATH="$SOURCE" bash scripts/with_ffmpeg.sh cloud "$PY" -B -m scripts.check_runtime --profile cloud-cuda \
  2>&1 | tee "$VLA_CLOUD_ROOT/logs/runtime.log"
```

提交必须是 `39be85cdae8652aff83336e45f18e65693721f92`，工作区应干净。保留 `resolution.json`、`resolved-constraints.txt` 和 `installed-versions.txt`。runtime 日志须出现固定源码路径、torch 2.7.1+cu126/torchvision 0.22.1+cu126 并通过原生 BF16 矩阵运算和视频检查。CUDA 运行时由 PyTorch wheel 提供，`nvidia-smi` 的 CUDA 数字是驱动能力。

### 2. 权重、Tokenizer 与 strict load

按前节获批路径准备模型，权重传输后以流式 SHA256 核验。原始 config 可与固定归档的 config 对照。恢复 003.9 的 tokenizer 白名单至 HF_HUB_CACHE，保留链接与 refs/main。核对两个文件 SHA256 与 EXPERIMENTS，再执行：

```bash
BASE="$VLA_CLOUD_ROOT/models/pi0_old_8f50aac"
PYTHONPATH="$SOURCE" "$PY" -B -m scripts.check_tokenizer "$HF_HUB_CACHE" > "$VLA_CLOUD_ROOT/outputs/tokenizer.json"
PYTHONPATH="$SOURCE" "$PY" -B -m scripts.load_model --base-checkpoint "$BASE" --source "$SOURCE" \
  2>&1 | tee "$VLA_CLOUD_ROOT/logs/base-load.log"
```


### 3–5. 通用模型显存、合成输入与连续 Chunk

在第二终端运行 `watch -n 1 bash scripts/cloud_gpu.sh` 定时看 MiB 采样，或用 `nvidia-smi --query-gpu=timestamp,memory.used,memory.free,utilization.gpu --format=csv -l 1 > "$VLA_CLOUD_ROOT/logs/gpu-samples.csv"` 持久记录，结束 Ctrl+C。第 3–5 阶段可用同一次加载运行，序号 0 作为首轮，1–4 检查连续独立采样：

```bash
PYTHONPATH="$SOURCE" "$PY" -B -m scripts.load_model --base-checkpoint "$BASE" --source "$SOURCE" --base-repeats 5 \
  2>&1 | tee "$VLA_CLOUD_ROOT/logs/base-inference.log"
```

合成 RGB 为 224×224 黑底红方块，六维测试状态为 [0,10,-10,5,-5,15]，内部零填充至 32，指令为 Pick up the red block.。每轮设置独立 seed、CUDA 同步并检查原始输出 shape [1,50,32]、dtype、有限值、耗时和显存，归档首轮及热轮中位数。基础模型没有 RoArm 输出语义，此测试调用官方 flow-matching sampler，结果只用于离线验收。仅需单次时 `--base-repeats 1`。显存分配、实例规格与耗时以实际记录为准。

### 6. RoArm 绑定后的本地/云端通信

真实训练统计、绑定和导出通过 [TRAINING](TRAINING.md#vla-dev-0082--六维绑定交接) 后，准备独立云端配置 BOUND。先运行 `"$PY" -B -m scripts.load_model --config "$BOUND" --preflight` 校验绑定和文件，再运行相同入口 `--smoke`，要求输出六维、有限值并记录显存/耗时。两个命令从项目目录运行，沿用已导出的离线缓存变量。

```bash
bash scripts/start_cloud.sh "$PY" "$BOUND" > "$VLA_CLOUD_ROOT/logs/service.log" 2>&1 &
printf '%s\n' "$!" > "$VLA_CLOUD_ROOT/logs/service.pid"
# 另在本地按已核实的端口和主机密钥建立转发。
```

从本地项目目录调用既有 PolicyClient，不实例化任何机械臂。把验收用相机字段、宽高替换为绑定值，并以已审阅的六维离线状态替换零值。以下输入标为 SYNTHETIC_TEST，不接执行器：

```python
import time
from uuid import uuid4
from app.observation import Frame, Observation
from app.transport import PolicyClient

key, height, width = "observation.images.REPLACE", 224, 224
fixture = Frame(height, width, bytes(height * width * 3))
session = f"offline-{uuid4().hex}"
client = PolicyClient(port=8765, width=6, timeout=60)
client.reset(session)
try:
    client.check_connection()
    for seq in range(5):
        obs = Observation((0.,) * 6, {key: fixture}, "Pick up the red block.",
                          time.time(), session, seq)
        start = time.monotonic()
        chunk = client.predict_chunk(obs)
        assert len(chunk.actions) == 50
        assert all(len(a.values) == 6 and (a.source, a.unit, a.semantics)
                   == ("pi0", "degree", "absolute_joint") for a in chunk.actions)
        print(seq, len(chunk.actions), time.monotonic() - start)
finally:
    client.close()
```

将代码保存为本机临时脚本后从项目目录用 `PYTHONPATH="$PWD" "$PY_LOCAL" -B /绝对路径/脚本.py` 运行。有效期、时钟差、序号、断线、超时和重连另逐项验收，时延超预算即失败。现有本地 007 证据覆盖模拟链，真实链待验。缺合法的六维 checkpoint 时停在第 5 阶段，继续保留第 6 阶段门控。

停止服务前核对 PID 与日志，运行 `bash scripts/stop_cloud.sh "$(cat "$VLA_CLOUD_ROOT/logs/service.pid")"`，另在本地 Ctrl+C 关闭 SSH。先审查日志白名单，再使用 `cloud_artifacts.sh backup`。获准回传后在新目录 `restore`，核对 SHA256 和日志可读，再在控制台按授权停止/释放实例并检查余留收费盘。本轮仅在本地验证 Bash 语法、离线 Tokenizer、CUDA/绑定失败路径、结果备份与恢复。

## 当前执行环境 · VLA-DEV-004.1 Vast.ai → VLA-DEV-004.2


### 启动前核算

19:56 KST 快照余额 $24.94、累计支出约 $0.06，含两次短启，准确累计运行分钟数待确认。运行报价约 $0.492/h（GPU $0.467/h，磁盘 $0.025/h），停机磁盘约 $0.60/日，出站/入站约 $4/$2.667 每 TB。按快照总费用名义余额为 $4.94，当前可用额度还须扣除新增留盘及预计网络费用。不要用 $0.06 倒推既有 GPU 时长或计算费用，因为它含多类账单。重启前从实际记录计算：剩余累计时长为 4 小时减既有运行时长，剩余计算费为 $2 减既有 GPU 计算费，剩余总支出为 $5 减当前累计总支出。运行上限取这三项预算及停机余量共同允许的时间，并继续计入保留磁盘。只使用该实例。余额归零、三小时保护脚本和停机都无法硬封顶 $5。保护仅见启用标记，触发未验证且每次启动重新计时。用户已选择保留实例。

### 004.2 第 1 阶段 · 环境和 CUDA

在用户用私有 SSH 登录后，核对 `nvidia-smi`、`nvcc --version`、`python3.10 --version`、`df -h /workspace` 与 `free -h`。只有现有脚本已经通过另行认可的方式出现在云端，才从项目目录继续下列操作。此前 AutoDL 路径换为 `/workspace`，镜像自带 `/venv/main` 与项目依赖各自隔离。

```bash
set -euo pipefail
export VLA_CLOUD_ROOT=/workspace/roarm-vla
mkdir -p "$VLA_CLOUD_ROOT"/{environments,models,outputs,logs,dependency_locks,cache}
python3.10 -m venv "$VLA_CLOUD_ROOT/environments/pi0-cu126"
PY="$VLA_CLOUD_ROOT/environments/pi0-cu126/bin/python"
# SOURCE 指向可核实的官方公开 Waveshare checkout。
test "$(git -C "$SOURCE" rev-parse HEAD)" = 39be85cdae8652aff83336e45f18e65693721f92
test -z "$(git -C "$SOURCE" status --porcelain)"
bash scripts/install_cloud.sh "$PY" "$SOURCE" /tmp/vla-vast-resolve
# 核对解析结果后执行，VLA_FFMPEG_BIN_DIR 使用已核验的 libsvtav1 工具目录。
bash scripts/install_cloud.sh "$PY" "$SOURCE" /tmp/vla-vast-install --apply
cp /tmp/vla-vast-install/{resolution.json,resolved-constraints.txt,installed-versions.txt} "$VLA_CLOUD_ROOT/dependency_locks/"
"$PY" -I -m pip check
bash scripts/cloud_gpu.sh | tee "$VLA_CLOUD_ROOT/logs/gpu.csv"
PYTHONPATH="$SOURCE" bash scripts/with_ffmpeg.sh cloud "$PY" -B -m scripts.check_runtime --profile cloud-cuda \
  2>&1 | tee "$VLA_CLOUD_ROOT/logs/runtime.log"
```

验收为固定 cu126 wheel 和 Transformers 4.48.1、单卡 CUDA 实算、原生 BF16 矩阵运算、pip check、版本锁与视频依赖检查。首次安装尚未执行。未授权传输时，模型和 Tokenizer 继续留在本地。004.2 后续采用既有 008.4 命令，固定 π0 权重和两份 Tokenizer 获准后才迁移和校验，不重新下载 π0 权重。基础严格加载与 `--base-repeats 5` 验收原始 `[1,50,32]` 输出，仅记录首轮/热轮、峰值显存、有限值及形状。24 GB 显存能否满足当前加载器的峰值仍待实测。缺少正式 RoArm 绑定及归一化统计时，训练、六维部署和实机控制继续暂停。

## VLA-DEV-004.2 · Vast.ai 停机阶段交接与命令

本节以 63306158 为唯一当前目标，AutoDL 和 RunPod 章节供历史参考及备用。本地准备完成，云端验收尚未启动。004.1 信息来自用户报告。批准重启前查看实际累计时长、GPU 计算费、总支出、实时费率及停机留盘计划。按 4 h、$2、$5 三个既有累计上限分别扣除历史值和拟新增费用，留出停止和核账时间。19:56 KST 快照约 $0.06 已支出，最新剩余额度待核验。三小时脚本的触发尚未验证。

### 004.2.1 连接、挂载和预算，需用户操作

控制台重新确认实例、GPU、当前费率、SSH 用户/地址/端口和主机身份。PowerShell 继续使用本机密钥：

```powershell
$VastHost = '控制台当前地址'
$VastPort = 12345  # 替换为控制台当前端口
$VastUser = '控制台当前用户'
$VastKey = "$env:USERPROFILE\.ssh\id_ed25519_vast_vla0041"
$Target = "${VastUser}@${VastHost}"
ssh -o StrictHostKeyChecking=yes -i $VastKey -p $VastPort $Target
```


首次登录先执行：

```bash
cat /etc/os-release
command -v python3.10
python3.10 --version
nvidia-smi
nvcc --version
lscpu
free -h
findmnt -T /workspace
df -hT /workspace
stat -f /workspace
test -d /workspace && test -w /workspace
```

90 GB 是用户报告的容器盘配额，当前文件系统可用量、挂载来源和保留范围待复核。读取控制台保留规则，并在获准时通过实际运行目录写入小标记，在下一次计划内启动复核文件及校验。停止与重新创建实例的保留行为分别确认。先核对 `/workspace` 再选路径，若空间或保留范围不符，暂停确认。不得假设 AutoDL 挂载或另买卷。按源文件约 14.023 GB、解包与压缩缓存同时保留时约 14.029 GB 的 A/C/D 占用估算，另纳入 Python wheel/解包、独立 venv、解析副本及输出空间。建议模型上传前至少保留 30 GiB 可用作为安装与运行余量规划，按云端实际用量调整。

### 004.2.1 传输清单（仅准备）


| 类别 | 项目与大小 | 校验及预计流量 |
| --- | --- | --- |
| A | 20 个文件、78363 B。A-runtime.tgz 24741 B，含安装、运行诊断、基础 π0 及备份所需代码、锁和配置 | SHA256 d7ec1b3d338617fa73703d37fb8558f55278385566c95537e40cdeb1f4837545 |
| B | 官方 checkout 330 个跟踪条目。备选本地 git archive 17438720 B | archive SHA256 ff6d512929807b0a10dcc5843829151c607786a42ad9719e05ff380dc98236e5。首选云端从公开地址获取固定提交，实际 Git 流量未知。现有安装器需要可运行 git archive 的 checkout，仅复制源码 tar 不够 |
| D | 两个 blob、两个相对符号链接、refs/main，普通文件 17589612 B。D-tokenizer.tgz 4846216 B | SHA256 f2ce9f58300f0c5b2ee5f97d6dd103b7a3dd1e7fe16efd4329ec538fdea1a8e9。两内容文件哈希与 003.9 一致 |
| E | 未来 outputs、logs、dependency_locks 经审阅后的归档及其 .sha256，两件回传 | 实际内部文件数、大小及 SHA256 待生成。若归档 100 MB，按 $4/TB 约 $0.0004 |


获准 A 的候选 PowerShell 命令（路径先替换为已核准的归档路径）：

```powershell
scp -o StrictHostKeyChecking=yes -i $VastKey -P $VastPort $BundleA "${Target}:/workspace/roarm-vla/incoming/"
```


### 004.2.2 Python 环境和 CUDA 实算，待云端执行

```bash
set -euo pipefail
export VLA_CLOUD_ROOT=/workspace/roarm-vla
R="$VLA_CLOUD_ROOT"
mkdir -p "$R"/{project,incoming,environments,models,cache,outputs,logs,dependency_locks}
# A 归档经单独授权到位后。
cd "$R/incoming"
printf '%s  %s\n' d7ec1b3d338617fa73703d37fb8558f55278385566c95537e40cdeb1f4837545 A-runtime.tgz | sha256sum -c
tar -xzf A-runtime.tgz -C "$R/project"
SOURCE="$R/lerobot_waveshare"
REV=39be85cdae8652aff83336e45f18e65693721f92
git init "$SOURCE"
git -C "$SOURCE" fetch --depth 1 https://github.com/waveshareteam/lerobot.git "$REV"
git -C "$SOURCE" checkout --detach FETCH_HEAD
test "$(git -C "$SOURCE" rev-parse HEAD)" = "$REV"
test -z "$(git -C "$SOURCE" status --porcelain)"
python3.10 -m venv "$R/environments/pi0-cu126"
PY="$R/environments/pi0-cu126/bin/python"
"$PY" -I -c 'import sys; assert sys.version_info[:2] == (3,10) and sys.prefix != sys.base_prefix; print(sys.executable)'
unset PYTHONPATH PYTHONHOME
export PIP_CACHE_DIR="$R/cache/pip"
cd "$R/project"
WS=$(mktemp -d "$R/install-work.XXXXXX")
{ time bash scripts/install_cloud.sh "$PY" "$SOURCE" "$WS/resolve"; } 2>&1 | tee "$R/logs/resolve.log"
# 审阅 "$WS/resolve/resolution.json" 中依赖、指定 wheel 和来源后，再运行下一行。
{ time bash scripts/install_cloud.sh "$PY" "$SOURCE" "$WS/apply" --apply; } 2>&1 | tee "$R/logs/install.log"
cp "$WS/apply/"{resolution.json,resolved-constraints.txt,installed-versions.txt,installed.json} "$R/dependency_locks/"
"$PY" -I -m pip check | tee "$R/logs/pip-check.log"
bash scripts/cloud_gpu.sh | tee "$R/logs/gpu.csv"
du -sh "$R/environments" "$R/cache" "$WS"
df -h "$R"
```

安装脚本一次解析并安装固定 PyTorch/torchvision 与 Waveshare [pi0] extras；它在 --apply 中重新解析并以该次报告生成约束文件。审阅两份解析报告中的包版本和下载来源，CPU 的 ENV-002 133 包锁用于对照。若仅在镜像缺少 venv 或 libsvtav1 时，记录缺项，按获准方式最小补齐。GPU 算术与视频依赖可分设验收状态。运行：

```bash
"$PY" -B - <<'PY' | tee "$R/logs/cuda-arithmetic.log"
import torch
import torchvision
from importlib.metadata import version
assert (torch.__version__, torchvision.__version__, version("transformers"), version("lerobot")) == (
    "2.7.1+cu126", "0.22.1+cu126", "4.48.1", "0.1.0")
print(torch.__version__, torchvision.__version__, torch.version.cuda)
assert torch.cuda.is_available() and torch.cuda.device_count() == 1
print(torch.cuda.get_device_name(), torch.cuda.get_device_capability())
assert torch.cuda.is_bf16_supported(including_emulation=False)
assert (torch.arange(4, device="cuda") ** 2).sum().item() == 14
a = torch.ones((16, 16), dtype=torch.bfloat16, device="cuda")
out = a @ a
torch.cuda.synchronize()
assert out.dtype == torch.bfloat16 and torch.isfinite(out).all().item() and (out == 16).all().item()
print("CUDA tensor and native BF16 matrix multiplication verified")
PY
export VLA_FFMPEG_BIN_DIR=/核实后填写含libsvtav1的目录
PYTHONPATH="$SOURCE" bash scripts/with_ffmpeg.sh cloud "$PY" -B -m scripts.check_runtime --profile cloud-cuda \
  2>&1 | tee "$R/logs/runtime.log"
```

预计硬件/连接 5–10 分钟，解析/安装 15–45 分钟，CUDA 和依赖测试 2–10 分钟；为计划区间，实际记录安装墙钟、版本、占用、GPU 与费用。任何阶段出现预算不足或报错，保留日志并按控制台停止流程处理。驱动报告、PyTorch 设备检测、CUDA 张量运算与 BF16 运算均独立记录。未验证点包括实际镜像中 FFmpeg/libsvtav1、依赖解析、GPU 驱动恢复。

### 004.2.3 固定模型与 Tokenizer CUDA 验收，待单独传输授权

从 `$R/project` 运行。创建 `$R/models/pi0_old_8f50aac` 和 `$R/cache/huggingface/hub` 后，在对应阶段上传 C/D。运行：

```bash
export HF_HOME="$R/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_DATASETS_OFFLINE=1
BASE="$R/models/pi0_old_8f50aac"
( cd "$BASE" && sha256sum -c model-sums.sha256 )
( cd "$R/incoming" &&
  printf '%s  %s\n' f2ce9f58300f0c5b2ee5f97d6dd103b7a3dd1e7fe16efd4329ec538fdea1a8e9 D-tokenizer.tgz | sha256sum -c &&
  tar -xzf D-tokenizer.tgz -C "$HF_HUB_CACHE" )
PYTHONPATH="$SOURCE" "$PY" -B -m scripts.check_tokenizer "$HF_HUB_CACHE" > "$R/outputs/tokenizer.json"
# 对照 transfer-manifest.json 与 003.9 的两个文件 SHA256。
# 同一进程先严格加载并打印缺/额外键、dtype 和显存，再连续做五次推理。
PYTHONPATH="$SOURCE" "$PY" -B -m scripts.load_model --base-checkpoint "$BASE" --source "$SOURCE" --base-repeats 5 \
  2>&1 | tee "$R/logs/base-inference.log"
# 审阅三类目录后备份，两个输出文件按授权回传。
bash scripts/cloud_artifacts.sh backup "$R" "$R/results-004.2.tgz"
```

模型入口会再次自行核验固定权重。另一个终端可用 `watch -n 1 bash scripts/cloud_gpu.sh` 采样。成功条件为 strict 后缺键/额外键为空，输出 [1,50,32] 且有限，记录五次耗时、首轮/热轮、CUDA 已分配与保留显存及峰值。若 OOM，保留最后日志阶段、完整 stderr、GPU 采样和主存记录，暂停后续运行。预计哈希与恢复 2–10 分钟，加载和五轮推理暂预留 10–25 分钟，实测前不认定显存可行。回传用 PowerShell `scp -i $VastKey -P $VastPort "${Target}:/workspace/roarm-vla/results-004.2.tgz" .` 及对应 .sha256，核对后以 `cloud_artifacts.sh restore` 恢复到新目录。随后在控制台停止实例并确认状态和留盘费用。真实训练、六维绑定、通信与实机各自验收，继续暂停。

### 004.2 正式运行 · 授权、证据与快速恢复

用户已授权 A–E 和原实例启动/停机。004.2.1 启动前实际核对累计时长、GPU 费用、总账单和当前费率。快照累计 $0.07，当前剩余仍待核对。前三阶段按实际时间记账，剩余允许时长最后 15 分钟进入归档和停止。若无权使用用户的当前 SSH 会话，先由用户确认已可立即执行，再启动。

确认 /workspace 后，在获准的 SSH 会话创建 `/workspace/roarm-vla/outputs/persistence-004.2.txt`，写入实例 ID、任务编号与 UTC 时间，运行 `stat -c '%s %n' 文件` 和 `sha256sum 文件`，将正文与摘要纳入 E。下一次计划内启动先检查该标记及哈希。当前未验证停机重启后的保留性。

恢复时先复核控制台和 SSH，再检查标记、先前记录的 venv 解释器、四个依赖报告、官网 checkout HEAD/干净状态、模型文件大小和缓存。沿本章的 pip check、CUDA/BF16 小运算与离线 Tokenizer 快速检查继续。仅修复失效部分，venv 依赖锁和构建脚本保留为重建依据。是否原样保留项目与依赖由实际挂载及下次启动测试决定。

当前批准的 A 包已经固定哈希。附加统计通过下列远端内联观察命令执行，复用现有入口，无需更新归档或改官方文件。替代本章直接调用 load_model 的那一行，且仅在环境与 C/D 完成后运行：

```bash
PYTHONPATH="$SOURCE" "$PY" -B - "$BASE" "$SOURCE" <<'PY' 2>&1 | tee "$R/logs/base-inference.log"
import json
import resource
import statistics
import sys
import time

from scripts import load_model

load_model.offline()
import torch
from lerobot.common.policies.pi0.modeling_pi0 import PI0FlowMatching, PI0Policy

original_sample = PI0FlowMatching.sample_actions
original_denoise = PI0FlowMatching.denoise_step
original_loader = PI0Policy._load_as_safetensor
samples = []
denoise_calls = 0

def audited_denoise(model, *args, **kwargs):
    global denoise_calls
    denoise_calls += 1
    return original_denoise(model, *args, **kwargs)

def audited_load(cls, *args, **kwargs):
    model = original_loader(*args, **kwargs)
    print(json.dumps({"stage": "parameter_count",
                      "unique_parameter_elements": sum(p.numel() for p in model.parameters())}),
          flush=True)
    return model

def audited_sample(model, *args, **kwargs):
    if not samples:
        language = model.paligemma_with_expert.paligemma.language_model
        tied = language.get_input_embeddings().weight is language.get_output_embeddings().weight
        print(json.dumps({"stage": "runtime_shared_embedding", "tied_parameter": tied}), flush=True)
        if not tied:
            raise RuntimeError("严格加载后的语言模型权重未保持共享")
    start = time.monotonic()
    prior_calls = denoise_calls
    raw = original_sample(model, *args, **kwargs)
    torch.cuda.synchronize()
    seconds = time.monotonic() - start
    allocated = torch.cuda.memory_allocated()
    reserved = torch.cuda.memory_reserved()
    samples.append(seconds)
    print(json.dumps({"stage": "sample_statistics", "round": len(samples),
                      "shape": list(raw.shape), "dtype": str(raw.dtype),
                      "finite": bool(torch.isfinite(raw).all().item()),
                      "min": raw.min().item(), "max": raw.max().item(),
                      "mean": raw.float().mean().item(), "sample_seconds": seconds,
                      "cuda_allocated": allocated, "cuda_reserved": reserved,
                      "num_steps_config": model.config.num_steps,
                      "denoise_calls": denoise_calls - prior_calls,
                      "chunk_length": raw.shape[1]}), flush=True)
    return raw

PI0Policy._load_as_safetensor = classmethod(audited_load)
PI0FlowMatching.sample_actions = audited_sample
PI0FlowMatching.denoise_step = audited_denoise
base, source = sys.argv[1:]
sys.argv = ["scripts.load_model", "--base-checkpoint", base, "--source", source, "--base-repeats", "5"]
try:
    code = load_model.main()
    if code == 0 and len(samples) == 5:
        print(json.dumps({"stage": "sample_timing_summary", "first": samples[0],
                          "warm_median": statistics.median(samples[1:]),
                          "mean": statistics.mean(samples), "max": max(samples)}))
    raise SystemExit(code)
finally:
    print(json.dumps({"stage": "process_peak_memory",
                      "linux_max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}), flush=True)
PY
```

sample_seconds 在同步后、统计归约前取样。原有入口的计时和峰值同时保留，可能含附加测量开销。同时记录 num_steps 配置和 denoise_step 的实际调用次数。E 回传前审阅输出、依赖锁与日志，记下实际费用、平台终态，验证归档 SHA256 和独立恢复。退出 SSH 后仍须从控制台确认 Inactive。

## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2.1 · 累计授权更新（2026-11-30）

用户正式将 63306158 与 00000000 合计上限调整为累计运行 6 小时、GPU 计算费 $10、含存储流量总额 $15。本轮只可继续现有 00000000，完成后停机保留。新上限取代本轮旧 4 小时/$2/$5，旧记录保留。A–E、必要依赖与实验授权延续。禁止新增实例、充值、变更自动充值、长期套餐、销毁、越界传输、正式训练或实机。
启动/继续部署前核实两台累计时长、可用账单、现实例费率与控制台状态。允许可靠保守上界，剩余窗口取三项最紧约束，并预留 15 分钟归档停机。当前档案缺少现实例费率和累计运行证据。004.2.1 预算门控待核。复用 SSH Agent、别名、远端 A 包及历史测试，避免重复传输。

## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

00000000 已安装并通过 CUDA/BF16。保留 /workspace/roarm-vla/lerobot_waveshare.partial.* 的 Git 对象库，正式 worktree 依赖它。云端 venv 为 /workspace/roarm-vla/environments/pi0-cu126，VLA_FFMPEG_BIN_DIR 为 /workspace/roarm-vla/ffmpeg-bin。先核对 outputs/persistence-004.2.txt 的 SHA256 a58912578c08118101b73dae14da6be9113715086b6700720af66c924cbaf25b。当前仅有 models/pi0_old_8f50aac/model.safetensors.partial（82378752 B），待可在允许窗口内完成的传输。若续传，先校验本地与远端相同字节长度的前缀，完整文件仍须校验固定 SHA256 后才进入 strict 加载。

## FAST-003B · 00000000 匿名固定权重下载


### FAST-003B.1 云端短测

在云端使用官方固定地址，短测只请求 16 MiB，输出到 /dev/null。curl -q 禁止加载用户 curl 配置。不传凭据。

```bash
REV=8f50aacbe079a026391616cf22453de528f2a873
URL="https://huggingface.co/lerobot/pi0_old/resolve/$REV/model.safetensors"
curl -q -sS --fail --location --proto '=https' --proto-redir '=https' \
  --connect-timeout 10 --max-time 35 --range 0-16777215 --max-filesize 16777216 \
  --output /dev/null --write-out 'http=%{http_code} bytes=%{size_download} seconds=%{time_total} Bps=%{speed_download}\n' "$URL"
```


### FAST-003B.2 云端完整下载

从 /workspace/roarm-vla/project 运行。BASE 指向现存固定模型目录，PY 为独立云端 venv 的 Python。先校验 config.json，与原配置哈希 88699a427debc8a23494b4e1ec787acaba9612fde1962e48aeb33fb5e5c517ff 对照。用 `df -B1 "$BASE"` 核实 SDK 临时文件及最终文件的空间。已存在完整权重时先校验并复用。DOWNLOAD_LIMIT_SECONDS 由实际剩余预算扣除 SHA256、加载、推理、回传和停机余量得出。

```bash
set -o pipefail
env -u HF_TOKEN -u HUGGING_FACE_HUB_TOKEN -u HF_HUB_OFFLINE -u TRANSFORMERS_OFFLINE \
  HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HOME="$R/cache/pi0-download" \
  timeout "$DOWNLOAD_LIMIT_SECONDS" "$PY" -B -m scripts.fetch_pi0 "$BASE" --download-weights \
  2>&1 | tee "$R/logs/fast-003b-download.log"
```

既有 fetch_pi0 通过 Hugging Face SDK 使用 token=False、固定 revision 及 local_dir。
失败保留同一 BASE 下 SDK .cache/huggingface 部分缓存，不清理后重下。不读取或复制本地凭据。成功时脚本流式校验固定大小及 SHA256，并输出 weight-inventory.json。先审核实测清单，再恢复 HF_HUB_OFFLINE=1、TRANSFORMERS_OFFLINE=1、HF_DATASETS_OFFLINE=1 和原 Tokenizer 缓存。进入既有 FAST-004 内联观测入口，完整加载一次并推理五轮。回传、校验、恢复并确认 Inactive。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

已验证正式权重 /workspace/roarm-vla/models/pi0_old_8f50aac/model.safetensors，14,005,620,648 B，SHA256 229db1ecbab7025e02a6bc7e251dce6ca2a8102351b78ada462d2a5a46440b72。下次正常启动先核验持久化标记、venv、固定 Git worktree、完整权重和独立 Tokenizer 缓存。校验通过即复用，不从 Hub 重下。旧 SCP partial 未参与下载，继续保留。本次 strict/五轮日志已回传。仅待控制台确认 Inactive。

## DAY-01 收尾 · CLOSE-001–006

截至收尾，00000000 的 Stop 已请求，尚无用户提供的 Inactive 证据。最后有效证据为当日 SSH 检查在线、GPU 1 MiB/0%。累计计费时长和费用待核算。本收尾未 SSH、未启动或销毁实例、未改云端文件。下次仅在云端步骤确实需要且明确获准时恢复，优先检查既有磁盘、venv、模型和缓存。

## DAY-02 CONTINUE · 00000000 GPU 最新授权（2026-12-01）

用户授权现有 Vast.ai 00000000 的 VLA 主线计算、存储及必要实验流量，直至用户主动要求停止。此前累计 6 小时、GPU $10、总额 $15 的限制由本条取代，历史记录保留。本轮无 60 分钟窗口，暂不设时间或费用上限，常规 GPU 使用无需重复确认，单项完成后保持实例运行。计算安全、数据安全和验收边界继续适用。新增实例、充值或自动充值变更、销毁、上传私人数据或凭据、修改官方源码、破坏 ROS2 或其他 Python 环境、Git 提交及推送、未验收实机控制和正式训练均需独立授权。必要软件安装沿用既有授权。

### DAY-02.04 已验证的独立诊断路线

以项目白名单归档进入独立 staging，核对两端 SHA256。服务命令与 PID 见 outputs/DAY-02/04-raw-cloud/ssh-service.log。Ubuntu IPv4 回环 18766 的 relay 使用 Windows OpenSSH -W 127.0.0.1:18765 vla-gpu，严格核验主机密钥；云端探针仅绑定回环。由 scripts.raw_pi0_probe client 发送合成任务与读取原始张量证据。正式 Policy Server 和模型绑定配置保留原路径。结束时按进程工作目录和 argv 核验后停止探针，实例继续运行。


## CLOUD-PAUSE-001 · 用户主动暂停 GPU

现行状态为 GPU_PAUSED_BY_USER。Vast.ai 00000000 的连续 GPU 运行授权已暂停，DAY-02 CONTINUE 及此前授权原文保留为历史。只有用户明确恢复授权后，才可连接并开展云端计算或推理。实例启动由用户按恢复安排确认。

控制台状态为 PENDING_USER_STOP。用户亲自在 Vast 控制台对 00000000 执行 Stop，保留磁盘并确认 Inactive。

DAY-02.04.1–.9 与 DAY-03.01–.08 离线部分已归档。五轮推理、显存、延迟和异常通信证据位于 vla_project/outputs/DAY-02/04-raw-cloud/，DAY-03 证据位于 vla_project/outputs/DAY-03/。两份 SHA256SUMS 共 34 项复核通过。既有日志确认 π0 探针已退出（预期 SIGTERM，143）、SSH 隧道已关闭、证据已回传。GPU 初始 100% 利用率的根因仍未知。

保留现有 π0 权重、Tokenizer、固定 Waveshare 源码、CUDA Python venv 及持久化标记。恢复时先取得用户明确授权，确认 00000000 的控制台状态和保留磁盘，再按授权启动。随后通过原 SSH 别名核对持久化标记、资源版本及 GPU 状态，按需复用现有资源，仅对异常文件重新校验。

## VLA-DEV-011 · 真实 π0 接入前置

当前 GPU_PAUSED_BY_USER。本轮只运行 ENV-002 上的 route_c_preflight，核对固定 Waveshare、本地 Tokenizer、原始 π0 配置/大小/张量头及历史完整 SHA256 记录。基础模型 RAW_SYNTHETIC_ACTION 诊断与经训练、可输出部署宽度的正式 Policy Server 保持各自入口。

恢复授权后，先以固定运行时与审定配置执行 scripts.load_model --config BOUND --preflight。绑定须具备真实统计来源、相机、六维或十二维顺序、动作 degree/absolute_joint、效期和校准 ID。真实统计仅从审核通过的真实训练划分产生。空模板的 policy_server 启动在本地实测被拒绝。

未来运行时设置 VLA_CLOUD_ROOT 和 VLA_FFMPEG_BIN_DIR，使用 scripts/start_cloud.sh ABS_PY ABS_CONFIG 启动回环服务并记录 PID。仅在后续授权时通过受保护的 SSH 回环隧道访问，使用 PolicyClient 发送带 REAL_DATA degree 上下文的图像、状态、时间和任务。先做采样/通信和基于日志的验收，再独立授权实机闭环。用 scripts/stop_cloud.sh PID 停止经识别的本项目服务。当前未连接云端。

获准后用同一审定配置运行 python -B -m scripts.load_model --config BOUND --smoke，保存 strict、动作维度、相机字段、延迟、显存及模型 revision。先在隔离观测入口验证 PolicyClient.predict_chunk 的来源、序号、TTL 和形状，再进入真实驱动验收。基础 π0 原始动作块不进入控制器。
