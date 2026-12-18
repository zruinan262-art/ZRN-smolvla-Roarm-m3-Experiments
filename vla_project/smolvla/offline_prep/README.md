# M3S-SMOL-TRAIN-001 · 本地运行说明

当前仅 OFFLINE_PREP。下列命令由技术人员按阶段选用。**不要一次执行所有代码块。** 读取静态材料无须接电、开启传感器或运行服务。

## 001.0　工作路径

在 Windows 资源管理器直接打开以下文件，保留相邻目录与原始数据的相对位置。

```text
F:\VLA_Resources\SmolVLA\M3S-SMOL-TRAIN-001\reports\prep-20261217T101359Z\index.html
```

若需命令行，在 WSL Bash 的同一终端定义以下变量。D 是独立代码目录，P 是 F 盘项目，R 是本次报告，M 是本次清单，CLI 是统一入口。

```bash
cd /home/robotuser/roarm_ws/vla_project
D="$PWD/smolvla/offline_prep"
P=/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001
ID=prep-20261217T101359Z
R="$P/reports/$ID"
M="$P/manifests/$ID"
CLI="$D/run.sh"
```

run.sh 在写入前核实 F 盘来源、路径、可写权限和可用空间。仅对当前进程设置 TMPDIR、XDG、HF_HOME、HF_HUB_CACHE、HF_DATASETS_CACHE、HF_LEROBOT_HOME、TORCH_HOME 与 CUDA 缓存位置。禁用联网回退、Hub 推送、W&B 和 Rerun 统计。非训练入口屏蔽 GPU。未挂载或不可写时退出，绝不在系统盘创建替代路径。

下面三条按需选择。archive 核对两份原件，audit 沿用现成审计，preflight 汇总已做的预检和缺件，不启动训练。

```bash
bash "$CLI" archive
bash "$CLI" audit
bash "$CLI" preflight
```

首次执行的 `probe`、`audit`、`coverage_report`、`trace --precheck`、`precheck` 与 `precheck --fp32`，依次用于核验接口、逐帧审计、生成时间覆盖图、五组冻结模型诊断、合成单批原生精度与 FP32 检查点恢复。锁文件、版本和 CLI 帮助保存在 `$M`。默认不重复。

## 001.1　回看

view 在验收封存后返回现有中文查看页的路径，默认不监听、不加载模型。rerun 只打开本项目存档。关闭查看器即可退出。没有 WSLg 时直接使用 index.html，或播放 `$R/replay/phone-3fImHJ4k-full.mp4`。

```bash
bash "$CLI" view
bash "$CLI" rerun "$R/replay/phone-3fImHJ4k.rrd"
```

`replay` 是离线 RRD 文件生成器，无实机连接。已调用 `replay --history all` 和 `rrd_check` 生成并独立回读两段历史。`movie` 按相机变帧率生成 MP4，`webm` 经项目 `scripts/with_ffmpeg.sh auto` 输出 VP9 并比对 PTS。`compare --synthetic` 生成的五份合成曲线只在 `$R/SYNTHETIC_TEST/comparison`。可在原件 `$P/docs/SmolVLA-Viewer.html` 导入，原件自带初始显示为合成教学数据。

## 001.2　软件测试与台账

仅在相关模块变更后回归。test 执行离线单测，stream_test 模拟四路文件并发追加，budget_test 只模拟优化步计数与中断，inventory 统计真实回合。浏览器测试复用旧项目的无头浏览器，review 只用合成输入验证逐帧补标。M3S_RUN_ID 为新验收留独立编号。

```bash
bash "$CLI" test
bash "$CLI" stream_test
bash "$CLI" budget_test
bash "$CLI" inventory
M3S_RUN_ID="ui-$(date -u +%Y%m%dT%H%M%SZ)" bash "$D/browser-check.sh" review
bash "$D/browser-check.sh"
```

可单独演示合成记录器。访问 `http://127.0.0.1:8764`。`--review-fixture` 让 120 帧合成文件读完后进入补标。该模式不使用实机或相机。演示结束在运行终端按 Ctrl+C 关闭。

```bash
bash "$CLI" capture --synthetic "$P/raw/SYNTHETIC_TEST/check20-v1/test-check20-v1-0" --review-fixture --port 8764
```

## 001.2A　仅供未来明确授权的 CAPTURE

**本轮未运行。** 现场复验、实际记录通道和单次授权缺一不可。记录器只从已批准的上游读取新增文件，不打开设备、不配对手机。上游提供 profile.json、events.jsonl、frames.mjpg 和覆盖全程的 anchors.json。profile.unready.json 是禁用示例。各字段见采集协议。

```bash
bash "$CLI" capture --mode CAPTURE --inbox "$P/raw/inbox/front-pilot-001" --run-id capture-redball-001 --port 8764
```

`--inbox` 为批准的单向目录，`--run-id` 只用一次。电脑打开 `http://127.0.0.1:8764`，按操作卡示教。等到“已复读验收”，查看具体结果和回看链接，再用 Ctrl+C 关闭。记录软件无制动功能。异常封存旧数据，不自动重开。

以下操作仅针对已存在的唯一回合。如果有 COMMITTED 正常复核，没有则只做中断快照，预期拒收。命令不打开设备，不续写旧回合。

```bash
select_m3s_capture_episode() {
    set -- "$P"/raw/CAPTURE/capture-redball-001/ep-*
    test "$#" -eq 1 && test -f "$1/session.json" || return 2
    EP="$1"
    if test -f "$EP/COMMITTED.json"; then
        bash "$CLI" intake "$EP"
    else
        bash "$CLI" capture --recover "$EP"
    fi
}
select_m3s_capture_episode
```

## 001.3　数据集

只有上一步明确合格、变量 EP 对应正确原件，才允许生成以下训练分区。plan dataset 核对 accepted 索引和提交哈希，convert 自动在另一个进程执行 verify。本版本只含 train，应有 verified.json，不能有 READY。回放与回读使用同一新编号，episode 0 指首条示范。

```bash
bash "$CLI" plan dataset --version redball-one-v1 --train "$EP"
bash "$CLI" convert "$P/raw/CAPTURE/plans/redball-one-v1.json"
M3S_RUN_ID=redball-one-v1 bash "$CLI" replay --dataset "$P/datasets/CAPTURE/redball-one-v1/train" --episode 0
M3S_RUN_ID=redball-one-v1 bash "$CLI" rrd_check
```

批量时技术人员用 `plan dataset --version redball-front-v1` 并明确传入 `--train`、`--validation`、`--test` 三组已验收目录，不通配混选。实际目录在合格后产生。频率、场次与近重复家族不得混淆。`verify` 还能单独比对已封存版本，不会放行原先拒收的版本。

| 已执行的离线调用 | 作用和结果 |
|---|---|
| `bash "$CLI" fixture --id check20-v1 --fps 20` | 四条合成示范，两个 train，各一个 validation 和 test。 |
| `bash "$CLI" convert "$P/raw/SYNTHETIC_TEST/check20-v1/plan.json"` | 首版低方差统计复核失败，保留 REJECTED。 |
| `bash "$CLI" convert "$P/raw/SYNTHETIC_TEST/check20-v1/plan-v2.json"` | 同一批原件，check20-v2 共 480 帧通过。 |
| `bash "$CLI" convert "$P/raw/SYNTHETIC_TEST/check10-single-v2/plan.json"` | 10 Hz 单条 60 帧通过，首版 check10-single 因跳变拒收。 |
| `bash "$CLI" replay --dataset "$P/datasets/SYNTHETIC_TEST/check20-v2/validation" --episode 0` | 120 帧状态和目标分离回放，10 Hz 单条也已验证。 |

## 001.4　TensorBoard

`bash "$CLI" monitor --check` 已经从临时本地端口实际读回九组标签并关闭。下面一行仅在需要查看演示时运行。打开 `http://127.0.0.1:6006`。退出用 Ctrl+C，子进程随之停止。

```bash
bash "$CLI" monitor --serve "$P/runs/SYNTHETIC_TEST/$ID" --port 6006
```

将来已有真实 metrics.jsonl 才能用下列命令。`--import-log` 单独增量导入，`--serve` 每两秒读取新增步数，避免同时向同一目录运行两个写入器。原始指标不平滑，在 TensorBoard 将 Smoothing 设为 0。loss、梯度范数、学习率、吞吐、优化步耗时和微步数每优化步采样。验证 MAE 与保存版本按保存点采样。峰值显存取 CUDA 分配器实测，CPU 保持该项空缺。

```bash
RUN="$P/runs/TRAIN_LOCAL/redball-front-pilot-001"
bash "$CLI" monitor --serve "$RUN" --port 6006
```

## 001.4A　仅供以后明确选择 TRAIN_LOCAL

**当前不得执行。** 真实 READY、默认基座和 CUDA 条件尚未齐备。不会自动改用糖果基线、切 CPU、启用混合精度或 LoRA、下载权重或申请云资源。训练与恢复走本版原生 Policy 和 Dataset 的独立循环。

**小规模试训。** 收到明确许可后才生成哈希绑定的运行计划。试训限 10–20 个优化步，本例 20 步，保存 0、10、20，种子 42，batch 1、worker 0，微步累积 1，动作专家 FP32。设备选择 cuda，当前 CPU 构建会被阻止。若用户明确选择 CPU，需单独写明该设备并建立对应计划，结果不能当作 GPU 证据。

```bash
bash "$CLI" plan training --mode TRAIN_LOCAL --version redball-front-v1 --name redball-front-pilot-001 --base lerobot/smolvla_base --device cuda --phase trial --steps 20 --save-every 10
```

核对上述输出的计划、数据与基座哈希符合本次许可后，才允许启动下列一次试训。达到预算即停。

```bash
PLAN="$P/manifests/redball-front-pilot-001/plan.json"
bash "$CLI" train --mode TRAIN_LOCAL --plan "$PLAN"
```

**异常停止与恢复。** Ctrl+C 请求停止，保留 last.json 所指完整检查点。技术人员先检查 stopped.json 与实际已消耗的更新预算。只有另行确认剩余预算足以覆盖从 last 到原终点的优化步时，才执行下列命令。同一计划互斥运行，更新前先在计划旁的 usage.json 原子登记占用。若中断时占用次数超过已保存步数，程序以 UNSAVED_UPDATES_NEED_REVIEW 拒绝重跑。保留原目录并核对计划，绝不清零或自动追加步数。配置、哈希或预算变化会拒绝。父运行保留，恢复写入新目录，不加载 .partial 目录。程序不会在故障后自动重试。

```bash
PLAN="$P/manifests/redball-front-pilot-001/plan.json"
RUN="$P/runs/TRAIN_LOCAL/redball-front-pilot-001"
bash "$CLI" resume --mode TRAIN_LOCAL --plan "$PLAN" --parent "$RUN" --new-id redball-front-pilot-001-r1
```

**正式微调。** 先用通过的试训 completed.json 核算更新时间、验证和存盘耗时、可保留检查点及真实峰值，提出 `--phase formal`、`--trial-evidence`、`--steps`、`--save-every` 明确方案。用户选定预算后才生成新计划。有效批次为 1 × accumulation，每优化步一次 AdamW 与余弦调度。基座冻结，检查点保存动作专家、处理器、训练统计、随机状态、优化器、调度器和数据哈希。只用验证 MAE 选版本，同分取更早者。OOM、非有限值、数据异常或磁盘风险即停止。

## 001.5　仅供以后明确选择 REPLAY

每个代码框是独立入口。只有指定版本与场景获授权后才执行。现在直接打开静态查看页即可浏览五组原有结果。

历史帧 200002 仅使用本机第三方迁移权重。`trace` 输出完整 JSON 和处理图。`--task` 为实际输入文字。

```bash
bash "$CLI" trace --mode REPLAY --sample 200002 --task 'Put the red ball into the left basket.'
```

真实试训就绪后，compare 固定验证帧、五阶段和三个种子，输出到 `reports/comparison` 的唯一运行子目录，附 lineage。缺版本或无效块不导出。若使用恢复运行，须指定授权的续跑目录。

```bash
RUN="$P/runs/TRAIN_LOCAL/redball-front-pilot-001"
bash "$CLI" compare --mode REPLAY --run "$RUN" --steps 0 10 20
```

独立评估可选择 validation。最终 test 仅限已通过正式训练、已固定 best 且明确允许最终测试时使用。

```bash
RUN="$P/runs/TRAIN_LOCAL/redball-front-pilot-001"
bash "$CLI" evaluate --mode REPLAY --run "$RUN" --split validation --step best
```

本机重算服务仅在 REPLAY 模式下提供。按终端打印的回环地址访问，选帧、版本、输入指令后点击“重新推理”。服务无设备控制功能。Ctrl+C 退出。只获历史帧授权时用下面第一段。获真实试训版本授权时用第二段，两者不并行启动。

```bash
bash "$CLI" view --mode REPLAY --serve --port 8765
```

```bash
RUN="$P/runs/TRAIN_LOCAL/redball-front-pilot-001"
bash "$CLI" view --mode REPLAY --serve --port 8765 --run "$RUN"
```

## 001.6　环境与回退

`smolvla/env/bin/python` 复用 Python 3.12。仅通过进程级 PYTHONPATH 叠加 F 盘的 17 项可选依赖，含兼容的 PyAV 15.1.0。LeRobot、PyTorch 和旧环境均未升级。`dataset-extra.txt` 是补充清单，`manifests/prep-20261217T101359Z/requirements.lock` 是实际版本。Rerun 复用 `~/vla_envs/waveshare`，监控复用 `toolchain/envs/training-monitor`，无头测试复用 `/tmp/m3s-phone-002-test`。

补充依赖已经可用，无需再装。仅在需要重建且已确认 F 盘可写和余量时，向未占用的重建目录离线安装。缓存不齐全就停止并报告缺项。命令不替换工作环境。

```bash
HF_HUB_OFFLINE=1 UV_CACHE_DIR="$P/cache/uv" TMPDIR="$P/cache/tmp" \
  uv pip install --offline --no-deps --python "$PWD/smolvla/env/bin/python" \
  --target "$P/cache/rebuilt-extra-py312" -r "$D/dataset-extra.txt"
```

`bash "$CLI" seal` 核对交付摘要。也可在 WSL 执行以下标准校验。封存后不会重写本轮报告，浏览器复测的截图写入新的 ui 子目录。

```bash
sha256sum --check --quiet "$M/SHA256SUMS.txt"
```

关闭相关软件进程即可回退到既有项目。原始记录、失败证据、旧目录与权重保持只读。不覆盖旧编号，不清盘，不重置 Git，不从半成品恢复，也不向实机复播。
