# VLA-15D 模型选型

2026-11-30 · DAY-01 · Fast Track

- 主模型为 Physical Intelligence 的 π0（Pi-Zero）。π0.5 不在本次主模型决策内。
- SmolVLA 为备选，ACT 为非 VLA 对照。
- 15 天云端 GPU 租赁累计预算上限为 200000 KRW。优先云端 LoRA 微调和远程推理，本地负责数据采集、通信及机械臂控制。
- 保留 ROS2、ENV-002、ENV-003 和全部官方源码。VLA-003.4 大型依赖安装暂停，等待 π0 框架兼容性调查。

## 任务索引

在现有项目档案和学习档案未检出 VLA-SEL 历史索引。本表为 DAY-01 建立的工作索引，已确认项依据本轮用户决策，既有任务编号继续沿用。

| 编号 | 任务 | 状态 |
| --- | --- | --- |
| VLA-SEL-001 | 定义主模型及项目范围 | 已完成，π0 |
| VLA-SEL-002 | 定义备选及对照 | 已完成，SmolVLA / ACT |
| VLA-SEL-003 | 确定预算与本地/云端分工 | 已完成，租赁上限 200000 KRW |
| VLA-SEL-004 | 两份本地 LeRobot π0 源码调查 | 已验证，限源码与只读环境探测 |
| VLA-SEL-005 | Waveshare First 框架可行性验收 | 静态调查已验证，运行验收待完成 |
| VLA-SEL-006 | 核实 checkpoint、LoRA、依赖与显存 | 待完成，模型与依赖验收 |
| VLA-SEL-007 | 验收数据读回及单臂六维契约 | 待完成 |
| VLA-SEL-008 | 验收双臂十二维映射与模拟控制 | 待完成 |
| VLA-SEL-009 | 评估远程推理、时序与预算 | 待完成 |
| VLA-SEL-010 | 确认主模型及开发框架 | 主模型与主框架已确认，真实运行待验收 |

[DAY-01 学习记录与行号证据](daily_logs/2026-11-30.md)

## VLA-SEL-005 · Waveshare First

首选固定 Waveshare LeRobot 0.1.0，与云端保持同一源码提交。OpenPI 为备用路线，本阶段不引入 JAX 环境。框架为优先候选，运行验收待完成。首轮微调可评估 Action Expert 加投影层，LoRA 保持原项目优先方向。VLA-003.4 继续暂停。见 [DAY-01 证据与候选命令](daily_logs/2026-11-30.md#vla-sel-005-waveshare-first)。

## VLA-DEV-001 · DAY-01 工程框架

用户正式确认原始 π0 + Waveshare LeRobot 0.1.0 + PyTorch，固定提交 39be85cdae8652aff83336e45f18e65693721f92，硬件用 Waveshare RoArm SDK，本地 ENV-002。Action Expert 加投影层为首个训练候选，OpenPI 与 SmolVLA 保留备用。总租赁上限 200000 KRW。选型确认与运行验证分别记录。

## VLA-DEV-002 · DAY-01

VLA-SEL-006 锁定旧 π0 候选 revision 8f50aacbe079a026391616cf22453de528f2a873。静态 schema 与文件元数据已核对，历史配置的 features 为空。真实权重键、tokenizer 缓存、现场 features 与统计量待验证。见 [说明](RUNTIME_SETUP.md)。

## VLA-DEV-002.2 · 长期授权后复验

新增 config/pi0-pre-migration-metadata.json 保存公开元数据。与固定下载 revision、权重大小及哈希、本地 π0 配置字段和 tokenizer ID 比对通过。该记录只供验收，原始配置下载、tokenizer 加载和权重运行仍待验证。

## VLA-DEV-003.1 · 固定 π0 的真实加载条件

Waveshare 固定提交 39be85cdae8652aff83336e45f18e65693721f92。候选 lerobot/pi0_old 固定 revision 8f50aacbe079a026391616cf22453de528f2a873，完整权重 14,005,620,648 bytes。上游 config 的 input_features/output_features 为空，已验证官方解析。32 维是模型内部填充宽度，不等于机器人关节数。

已检查官方 `PreTrainedConfig.from_pretrained`、`PI0Policy` 和 `PreTrainedPolicy._load_as_safetensor`。项目先核对配置与权重 SHA256、权重大小、safetensors 头和形状，再严格加载。safetensors 可省略共享参数的等价别名，官方严格加载器拒绝其他缺键和多余键；不匹配形状在复制前拒绝。真实文件键、绑定后新增统计键、共享参数以及模型前向仍待权重验收。若原始快照经严格检查不能直接使用，需明确验证并产生带来源记录的转换或微调产物，再为产物单独记录配置与权重哈希。不得用 strict=False 作为验收。

每个 checkpoint 以真实训练/标定的相机字段、相机 CHW 形状、关节数和顺序、绝对关节角度语义作为绑定契约。六维单臂与十二维双臂分别绑定。训练统计来自对应 LeRobot v2.1 数据集的 episode 统计聚合或可审计的训练产物，记录来源、字段、样本与标定版本。加载检查逐项有限值与正标准差，仍需人工核对来源及对应关系。禁止用合成统计、零值填充或重复六维动作冒充十二维模型。
