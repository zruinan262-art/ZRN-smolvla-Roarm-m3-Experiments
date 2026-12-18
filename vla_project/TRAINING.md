# 训练

待完成。记录基础模型、数据版本、运行环境、配置、评估、失败及模型产物。云端执行和数据使用按项目授权。

## VLA-002.2 静态兼容性记录

ACT、pi0 有工厂，SmolVLA 与 pi0.5 在此提交无原生入口。选择上游固定版本先做离线 SmolVLA 流程验证，ACT 作本地基线。训练、算力和实际 GPU 仍待验证。

## VLA-002.2-2 远程证据与历史版本核对

首选评估 v0.3.3，原生 SmolVLA 和 v2.1 降低数据转换工作量；备选 v0.4.4，Python >=3.10、有 SmolVLA、需先验证 v3.0 转换。先测一个 episode 的加载、归一化和离线输出。50 为动作步数，32 为内部维度上限，两者均不能证明物理 6/12 通道的语义映射已验证。见 [v0.3.3 SmolVLA](https://github.com/huggingface/lerobot/blob/v0.3.3/src/lerobot/policies/smolvla/configuration_smolvla.py#L23-L43)。

## VLA-DEV-003 · 数据与统计门槛

在真实训练数据集上核验 `meta/info.json`、`meta/episodes_stats.jsonl`、相机字段、关节顺序和实际同步误差。归一化统计来自匹配的训练分布，并在部署配置登记 `stats_source` 与 `stats_reviewed`。六维、十二维分别准备导出清单和 checkpoint。VLA-DEV-002 的视频数据与 002.9 的时间戳夹具均为合成，保留隔离目录及标记。现有训练入口拒绝合成目录前缀或标记，MOCK 采集只产出项目 JSONL。

## VLA-DEV-005 · Action Expert 首轮准备

按成功/失败标记和 episode 划分训练、验证，保留校准版本、任务文本和六维顺序。固定训练 episode 列表，归一化统计从训练划分聚合，验证数据只做评估。具有 .pending 的数据集与 MOCK/SYNTHETIC 均拒绝。真实 π0 必须先严格加载，正式取可用的绑定 checkpoint。冻结视觉语言主干，使用已核对的 freeze_vision_encoder、train_expert_only、train_state_proj，继续 Action Expert 路线，LoRA/PEFT 未验证。

首步先用 train_one_step 无 --run 校验命令，再在授权云端以真实 6D 数据运行一步，确认有限 loss、有限梯度和实际峰值。常规训练另启保存 checkpoint 与 save_freq，归档 loss、torch CUDA 峰值、配置、训练状态和依赖，保留 outputs/checkpoints。固定官方训练配置的 resume 通过 --resume=true 与已保存训练配置/状态恢复，先实际做小运行验证恢复步号和 optimizer/lr。当前未运行真实训练、保存或恢复实测。

## VLA-DEV-007.6 · 入场预检

使用 train_one_step --preflight，成功也只验证输入，不加载模型。配置须绑定 reviewed checkpoint、哈希、动作绝对 degree、相机字段、设备标定和真实统计。capture_manifest.json 由现场验收后确认 source=real_teleop、calibration_id、dataset_version、accepted_episodes。训练与验证 episode 分组必须非空、唯一、互斥并属于已验收集合。训练命令仅把 train_episodes 传给 `--dataset.episodes`，留出验证集供后续独立评估。固定源码支持 seed、save_checkpoint、save_freq 和 resume。预检缺 tokenizer/CUDA/BF16 时拒绝正式启动。24 GiB 空闲是首轮预检下限，不保证模型可运行。输出磁盘保留 30 GiB，首轮推荐 48 GB 卡。

A 单步用 seed=1000、batch=1、workers=0、记录 Loss、LR、显存、步耗时。模型加载需先验证绑定。B 云端试短步数并设置 save_checkpoint/save_freq，检查完整训练状态、resume 及评估集。C 依据训练曲线、离线评估及真实抓取结果扩大。每次记录固定 revision、数据版本、实际 trainable 参数、随机种子、checkpoint、恢复点及 GPU 费用。复用 freeze_vision_encoder、train_expert_only、train_state_proj，不引入 LoRA/PEFT。

## VLA-DEV-008.2 · 六维绑定交接

复用 VLA-DEV-007.1 和单臂到货表。RoArm 数据的 state 是 follower 实测关节，action 是对时的绝对目标，均为 degree。顺序为 base、shoulder、elbow、wrist、roll、hand/gripper，对应 `app.teleop.JOINTS` 的六个完整名称。最后一维需现场确认夹爪模式、符号、零点、安全机械范围及目标与反馈的映射。原始 π0 的 32 维投影是内部宽度，六维归一化后填充至 32，选择动作时按绑定的 action feature 裁回六维并反归一化。相机为实际确定的 `observation.images.<名称>`，保存 HWC 媒体，模型配置声明 CHW RGB 并预处理至 224×224。ALOHA 转换保持关闭。双臂十二维继续延期。

1. 固定原始 checkpoint 和 LFS 清单。从权重来的是视觉、语言、专家和投影层参数。777 个存储张量中归一化项为 0。空特征装不出 RoArm 统计或合法动作空间，保持原始 config 原样。只做原始 strict 及内部 sampler 验证。
2. 在正式标定后保留实际采集的 LeRobot v2.1 数据、角色/关节顺序、RGB 相机和同步、质量清单、数据版本及 calibration_id。先按 episode 独立划分训练和验证，再仅用训练 episode 的真实 state/action 通过固定 LeRobot 的 `aggregate_stats` 计算 mean/std，归档输入 episode ID、计算方法和 SHA256。验证集独立。缺样本或 std 小于 1e-6 时暂停，补采和复核。
3. 固定官方 `factory.make_policy` 以数据集 metadata 生成 input/output feature 并传 `ds_meta.stats`。当前官方训练入口传 `dataset.meta`，其 `stats` 聚合整个数据根，`--dataset.episodes` 的子集统计是 `dataset.stats`，两者不同。正式启动需让官方训练 metadata 只看训练集，或由项目独立入口显式传入已审阅的训练统计，并验证同一份统计进入三处模块。用独立数据根时保留原始与重映射 episode ID 审计。官方默认非严格加载原始权重时，只有新生成的 state mean/std 与 target/output action mean/std 共六个参数可以出现在预期缺键列表。必须记录原始别名处理后的所有缺/额外键、逐键 shape，并核对六项统计已由真实训练数据初始化；其他差异立即停。项目 `train_one_step --run` 会先严格加载，适用于已绑定 checkpoint 的后续验收。原始 base 首轮绑定与有审计的微调导出仍待实现并用真实数据及 GPU 验证，当前不给其伪造的绑定或统计。
4. 保存为新 checkpoint，归档模型/配置/统计 SHA256、权重字节数、原始 revision 到派生产物版本的映射和训练参数。配置从 `config/cloud_pi0.json` 复制，填写 source、checkpoint、checkpoint_revision（可审计的派生版本标识，现有验证要求 40 位十六进制）、config_sha256、weight_size_bytes、weight_sha256、相机字段、关节顺序、动作 degree/absolute_joint、经审阅 TTL 与实际标定 ID。保持原始权重 revision 仅指原产物。填入 `stats_file/stats_sha256`。文件结构为 source=real_teleop、dataset_version、joint_names、calibration_id，以及 features 中 observation.state 与 action 各自的六维 mean/std。stats_source 与 dataset_version 一致。审阅来源及数值后再置 stats_reviewed=true。
5. 先 `scripts.load_model --config BOUND --preflight` 验元数据、文件哈希及 schema，再 `--smoke` 严格加载，运行时比较 checkpoint 的三处统计与审阅清单并验输出。后续连续 chunk 与远程通信仍是离线观测。现场验证、解锁与实机安全独立授权。MOCK 标定及统计不可进入此链。
