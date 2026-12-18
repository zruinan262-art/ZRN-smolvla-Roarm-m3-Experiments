# SMOL-FAST-TRACK-001 · DEMO-V1.5

验收窗口为 2026-12-08 至 2026-12-09（Asia/Seoul）。证据属于真实训练示范数据上的离线模型推理。

| 编号 | 状态 | 实际验收 |
|---|---|---|
| SMOL-001 | 已完成 | 固定版本、公开访问、许可、配置、机器资源和兼容性审计 |
| SMOL-002 | 已完成 | 独立 Ubuntu Python 3.12.16 与 LeRobot 0.6.2 CPU 环境 |
| SMOL-003.1–003.3 | 已完成 | 微调模型及对应数据集完整导入并校验 |
| SMOL-004.1 | 已验证 | Episode 0 双相机、状态、动作、任务和记录时间戳 |
| SMOL-004.2 | 已验证 | CPU 严格加载微调权重及原始前后处理 |
| SMOL-004.3 | 已验证 | 三个真实观测点各生成 50 步动作 |
| SMOL-004.4 | 已完成 | 逐关节 MAE、RMSE、范围及三幅动作对比图 |

## 资源与环境

F 盘根目录为 `/mnt/f/VLA_Resources/SmolVLA/`，对应 `F:\VLA_Resources\SmolVLA`。下载前核实有 519,509,753,856 B 可用。下载采用固定 revision 的单份文件。HF Hub、Datasets、Xet 和 Matplotlib 缓存指向 F 盘。未发现重复主权重或残留 .partial 文件。

| 公开资源 | Revision | 实际导入 |
|---|---|---|
| [微调模型](https://huggingface.co/polrolnik2/smolvla_roarm_m3_candy_pick_place) | e5c7ba30120e9607d23d64481b8ee7eee8fcf43a | 12 文件，910,294,141 B。主权重 906,712,552 B |
| [训练数据集](https://huggingface.co/datasets/rtrtwrw/roarm_m3_candy_pick_place) | b0f360f313dec836d91c4cdc6e825f6b14c29891 | 9 文件，244,595,268 B，含原始双路 AV1 视频、表和元数据 |
| [备用基础模型](https://huggingface.co/lerobot/smolvla_base) | 5e8d12a6e2975b0e5fce7c8caf47c371d257b6 | README 与配置 6,979 B，基础权重未下载 |
| [VLM 架构和处理器](https://huggingface.co/HuggingFaceTB/SmolVLM2-500M-Video-Instruct) | 4cde9d208e19519c36917aa170fffc7e381aa0ad | 11 个配置和 tokenizer 文件，无额外 VLM 权重 |

前三个目标仓库均公开免认证，卡片声明 Apache-2.0。按许可保留适用的版权和 NOTICE 信息，并遵守许可的再分发条款。训练设备、精确训练源码提交、物理采集标定和第三方素材的额外权利均为 NOT_VERIFIED。模型卡记载 LeRobot 0.6.2、20,000 steps、batch 64、BF16、seed 1000。本地安装相同版本号的上游源码快照 8352ca62。依赖见 [requirements-resolved.txt](requirements-resolved.txt)。CPU 环境使用 torch 2.9.1+cpu、torchvision 0.24.1+cpu、Transformers 5.5.4、PyAV 19.0.2、PyArrow 26.0.1、Matplotlib 3.11.2。主机 RAM 约 7.6 GiB。

Python 环境和工具位于 `vla_project/smolvla/{env,python,bootstrap,dependency-cache,configs,scripts,records}/`。模型及数据集位于 F 盘 `models/<仓库短名>/<revision>/` 和 `datasets/<仓库短名>/<revision>/`。完整逐文件字节数与散列在 F 盘 `manifests/import-results.json`、`manifests/backbone-metadata.json`、`manifests/SHA256SUMS`、`manifests/backbone-SHA256SUMS`。上游提供 SHA256 的 8 个导入文件与上游值一致。

## 数据、相机与模型接口

LeRobot v3.0，72 个 Episode，实际 Parquet 27,418 行，单任务「Pick up the candy and put it in the box」，采样 20 Hz。Episode 0 有 473 帧。Front 和 Wrist 为 640×480 的 AV1 视频，解码为 RGB，再转换为 float32 CHW [0,1]。原始 processor 把 front、wrist 映射到 camera1、camera2。模型配置包含 camera3 槽，本次真实输入只有两路，按模型配置允许缺省第三路。模型配置中的视觉特征形状为 3×256×256，模型内部 resize/pad 配置为 512×512。

State / Action 均为 float32 六维，顺序 `base.pos, shoulder.pos, elbow.pos, wrist.pos, roll.pos, gripper.pos`。原始检查点对 State / Action 使用 mean/std，对视觉使用 identity。完整均值、标准差和分位数见 `checkpoint-normalization.json`。关节物理单位、夹爪量纲、驱动映射、相机内外参和跨设备标定为 NOT_VERIFIED。三个取样点的双路视频 PTS 一致，相对表中时间戳最大误差 0.381 µs。Episode 0 整段表时间戳相对 20 Hz 网格最大偏差 0.763 µs。上述是记录时基比较。

## CPU 推理

关闭 CUDA 可见性与 Hugging Face 联网回退。使用本地 VLM 架构文件实例化，再由微调 checkpoint 严格加载所有权重。保留检查点自带的 tokenizer、原始预处理和反归一化后处理。使用 6 CPU 线程，加载及 processor 初始化 23.586 s，整个推理进程峰值 RSS 2,616,108 KiB（约 2.50 GiB）。每次原始和后处理张量均为 [1,50,6]，十步去噪，3/3 通过有限值检查。计时包含前后处理。

| Episode 0 帧 | 时间（s） | 推理（s） | 50×6 总体 MAE |
|---|---:|---:|---:|
| 0 | 0.00 | 7.195 | 0.03161 |
| 211 | 10.55 | 6.994 | 0.02174 |
| 423 | 21.15 | 7.110 | 0.01355 |

MAE 在数据集动作尺度上计算。例如帧 0 的 elbow / wrist MAE 分别约 0.0755 / 0.0662。帧 423 的 gripper 输出范围约 [-0.0472, 0.3075]，逐关节对应范围与参考动作均保留在结果 JSON。物理异常阈值和实际夹爪容差为 NOT_VERIFIED。样本来自训练数据中的一个 Episode，泛化和闭环抓取成功率为 NOT_VERIFIED。

## 产物、复现与兼容性

F 盘 `outputs/SMOL-FAST-TRACK-001/` 包含三对原始 RGB PNG、完整示范并排视频（H.264、1280×480、20 fps、473 帧、23.65 s、1,931,065 B）、State/Action 曲线、三幅模型与参考动作对比图、`dataset-observations.json`、`cpu-inference.json` 和 `checkpoint-normalization.json`。文件校验清单为 `manifests/SMOL-FAST-TRACK-001-outputs.sha256`。并排视频为训练人工示范，预测证据为离线动作和曲线，自主抓取视频未开展。

从工作区执行以下命令。data 读取数据并验证导出视频帧数，predict 加载权重并生成动作及对比曲线，verify 校验源文件及档案输出。

```bash
bash vla_project/smolvla/scripts/run-offline.sh data
bash vla_project/smolvla/scripts/run-offline.sh predict
bash vla_project/smolvla/scripts/run-offline.sh verify
```

重新运行 predict 会刷新推理结果及其中的耗时。原验收校验清单对应本次验收文件，重新做实验前可在独立输出目录保留原验收文件。

Demo V1 模拟采用合成视觉及 Mock 运动学，且对外使用既有规划/控制接口。此微调策略要求训练格式的双相机、状态和语言并输出六维动作块。接入前需核实关节方向、零位、动作语义、夹爪尺度和限位，配置 Front/Wrist 视角及时间同步。约 7 s 的推理耗时高于 20 Hz 下 50 步动作块覆盖的 2.5 s。仿真接入、任务迁移、实时闭环和物理抓取均为 NOT_VERIFIED。

## 独立后续计划

- SMOL-005 建立六维数据合同与只读动作映射检查。
- SMOL-006 在独立模拟入口验证双相机渲染、已记录观测回放和时间对齐。
- SMOL-007 在 Mock 模拟中验证动作裁剪、限位、碰撞检查、超时和停机。
- SMOL-008 执行独立 DEMO-V1.5 验收并保存演示和运行证据。

暂停点为 **SMOL-FAST-TRACK-001 / SMOL-004.4 OFFLINE_CPU_VALIDATED / PENDING_USER_REVIEW**。SMOL-005 至 SMOL-008 均未启动。原主线仍为 CLOSE-002，CLOUD-PAUSE-001 仍为 GPU_PAUSED_BY_USER。本轮未修改冻结功能、π0、Waveshare、ROS2 或 MoveIt2 环境。未使用云 GPU、训练、实机控制或执行 Git Commit、Tag、Push。
