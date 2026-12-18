# SMOL-M3S-PREP-001 · 端到端实验准备 · 2026-12-16

专项状态为 `INPUT_PREPROCESSING_VERIFIED / BLOCKED_DEPLOYMENT_MAPPING_AND_TASK_EVIDENCE`。硬件保持 `M3S-OFFLINE-PREP-001 / OFFLINE_VERIFIED / WAITING_FOR_LIGHTING_AND_ONSITE_SAFETY_EVIDENCE`。复用 F 盘固定快照和既有 CPU 输出，本轮读取配置、任务元数据及真实图像，运行图像预处理与 tokenizer，并追加一次固定训练帧的单路推理对照。实机运动指令计数为 0。

## 资产与适用性

| 资产 | 本轮核实 | 部署判断 |
|---|---|---|
| SmolVLA Base `5e8d12a6…` | 本地目录只有 README 和 config。配置声明 6D State/Action，三路图像槽，单路预处理可用。模型卡定位为用于下游微调的基础模型。 | 本地缺权重，当前无 Base 推理证据，也缺本机状态／动作和统计合同。 |
| 第三方微调 `e5c7ba30…` | 本地有权重、tokenizer、前后处理及统计。训练数据的 Front/Wrist 分别映射到 camera1/camera2。单路 camera1 图像预处理可用，过去的真实推理验证采用双相机。 | 单摄像头桌面俯视属于视角与输入分布变化。已有单路训练帧诊断输出，任务表现、Pro→S 关节与夹爪映射仍待验证。 |
| 72 Episode 数据集 `b0f360f3…` | 实际任务表仅有 `Pick up the candy and put it in the box`。27,418 帧，20 Hz，Front/Wrist 双路。来源调查支持 RoArm-M3 Pro 的目标位置序列。 | 可作接口与动作尺度审计基线。颜色、形状、左右框和连续四物体任务能力缺少直接训练或验收证据。 |

固定来源为 [Base](https://huggingface.co/lerobot/smolvla_base/tree/5e8d12a6e2975b0e5fce7c8caf47c371d257b6)、[第三方模型](https://huggingface.co/polrolnik2/smolvla_roarm_m3_candy_pick_place/tree/e5c7ba30120e9607d23d64481b8ee7eee8fcf43a)、[数据集](https://huggingface.co/datasets/rtrtwrw/roarm_m3_candy_pick_place/tree/b0f360f313dec836d91c4cdc6e825f6b14c29891)。历史证据见 [CPU 推理](REPORT.md)、[六轴来源](SMOL-005-RECOVERY-001.md)、[备选模型和安全审核](SMOL-005-RECOVERY-003.md)。

## 单摄像头与六轴检查

使用本地固定 LeRobot 源码的 `SmolVLAPolicy.prepare_images` 和两份真实模型配置，从 CAM-001 归档 JPEG 读取原始 1920×1080 RGB，另用保存的原图 ROI [800,4,1088,1055]。RGB 转 CHW float32 [0,1]，按模型实现保持比例缩放及填充至 512×512，映射至 [-1,1]。两份配置各测试全幅与 ROI，每次只提供 camera1，均得到 [1,3,512,512] 和一个有效图像 mask。empty_cameras=0 跳过缺省通道。整帧仍可归档。此测试只调用图像函数，未生成模型动作或合成状态。

旧归档机位的原图应用当前 ROI 时左框曾被截断。另读同一现行实时预览的新帧，当前构图下两框、中央目标和可见机械臂都在 ROI 内，画面另有一个蓝球，V2 基准场景需移除。正式验收期间固定构图，并按操作者约定明确标记物理左／右框。第三方 tokenizer 对两条正式指令分别产生 10 和 24 个 token，均低于 48 上限。语义执行能力待测。[静态输入审计](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/audit.json) · [现行 ROI 画面](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/live-roi.jpg)

六轴列顺序为 `base.pos, shoulder.pos, elbow.pos, wrist.pos, roll.pos, gripper.pos`。现有第三方 checkpoint 使用 State mean/std、Action mean/std 及图像 Identity；反归一化回数据集数值尺度。标准差与均值来自原始 processor，直接复用归档统计。特定 Pro 回放支持类似弧度的编码器值作为绝对目标，采集源码和跨型号轴向、机械零点、偏置及夹爪量纲仍缺。RoArm-M3-S 的原始遥测字段 `b,s,e,t,r,g` 为弧度，SDK 的夹爪另有 π−g 换算。历史恒等映射审计有 16,000 动作帧至少一轴超出 S 模型位置界限。先量测、建立双向变换并审计，再考虑本机控制。[固定归一化参数](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-FAST-TRACK-001/checkpoint-normalization.json) · [既有动作映射审计](SMOL-005-RECOVERY-001.md)

既有双相机、六线程 CPU 推理为 6.994～7.195 s，另有两次静态双相机诊断为 7.131～7.258 s。每块 50 步，按训练 20 Hz 名义时长 2.5 s。现有结果支持离线筛查，进入连续闭环前需测单路推理吞吐、观测时效与块执行。训练时间尺度继续纳入审计。当前被动关节遥测约 1 Hz，需另验收闭环状态更新及共同时间域。原锁定适配器可审计 shape [1,50,6]、有限值、期限和代次；经验证的机器人单位路径才进入限位、速度、全连杆碰撞和联机停止检查，固定候选模型尚未通过第一道映射门。

## 最快的分阶段验收路线

1. **无训练候选优先。** 先复用第三方权重及原处理器，静态查找是否已有来源可追溯的单摄像头 M3-S 策略或匹配数据。保留 Base 作后续备选，取得权重与本机合同后再考虑。上一次公开资源审计已有结果，本轮沿用其范围。
2. **获得真实同步输入和可追溯映射。** 完成现场硬件、安全和 M3S-002，并核实源侧关节接口或候选权重的采集合同。静止场景分组记录真实 CAM-001 帧及同一时基的真实状态，从当前 ROI 和全幅中选能同时覆盖两框、目标及操作区的一种。相机仅传 camera1，保留原 token 化及归一化接口。
3. **先审计推理，再争取 V1 授权。** 复用 `offline.py predict` 的严格加载和权重自带前后处理作为实现参考，既有命令用于归档双相机基线。真实场景入口需适配实际同步记录，输出独立 F 盘审计目录，逐次保存原图/ROI 版本、真实状态、指令、原始与反归一化动作、时延与拒绝原因。使用变换后的有界动作路径及真实场景碰撞检查。预留相同场景下替换颜色、形状或左／右框的对照，观察动作是否随语言改变。解释力有限时保持实机门控。经单独授权且硬件、映射、停止和时效均通过后，先从四种物体中指定一个完成 V1。
4. **V2 复用完整闭环。** V1 通过后摆齐四种指定物体，由一次分类指令触发连续闭环。成功由独立人工或结果评估确认，记录每件物体最终归属、掉落、重复抓取、错误投放、停机与是否完成四件。候选无训练方案经实际验收表现不足时，再以本机少量示教微调；从最小有效集开始，按完整 Episode 留出验证。训练另行授权。

## 无本机训练方案 · 单路对照

用同一归档训练 Episode 0 第 0 帧的真实 Front 图像、同步真实六轴记录和原任务文本，省略 Wrist。使用该固定权重的原前后处理，六线程 CPU 严格加载后生成一次有限的 [1,50,6] 输出。单路耗时 5.961 s，数据集尺度总体 MAE 0.39964；同帧既有双路结果为 7.195 s、MAE 0.03161。两者均为训练域单帧对照。单路虽然可运行，误差约为同帧双路的 12.6 倍，暂不把该糖果权重视为单摄像头实机候选已通过。5.961 s 仍长于训练时间尺度下 2.5 s 的动作块。[单路诊断与未执行动作](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/front-only-frame-0000.json)

复验入口为 `m3s_front_only.py`，使用固定本地环境和 HF 离线模式，已存在诊断文件时退出以保护证据。

### V1 观测准备暂停点

新增 `m3s_v1_observe.py`，用当前 1080p 原始 JPEG 和同一观测窗口内真实的 Wi-Fi 六轴反馈生成审计样本。采样记录主机接收时间差，实际曝光与运动状态的精确同步仍待验证。第一份样本已落到 F 盘，属于现场接口检查，还未摆放 V1 正式目标。模型未前向推理，运动命令 0 条。用户关机暂停，恢复后进入红球与左框场景准备，并继续状态和动作映射审核。[观测样本](/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.0afvnkbj/observation.json)
