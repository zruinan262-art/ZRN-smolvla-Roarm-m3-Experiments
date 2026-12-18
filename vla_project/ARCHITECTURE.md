# 系统架构

## 当前有效技术路线 · 2026-11-30

- Waveshare First，固定提交负责 π0 适配和 LeRobot v2.1 数据链。
- π0 为主模型，Action Expert 微调为当前方向，包含经审阅的 State/Action Projection。
- 当前云端实例为 Vast.ai 63306158，VLA-DEV-004.1 已完成并停机保留。AutoDL 属于先前方案。本地保留动作校验、失效停机与安全控制。
- 优先单臂六维，双臂十二维留作后续扩展。
- SmolVLA 为备用路线。LoRA 为历史候选方案，固定版本支持尚未确认。
- 首次通用 GPU 验收见 [部署](DEPLOYMENT.md)，六维交接见 [训练](TRAINING.md#vla-dev-0082--六维绑定交接)。


候选数据流为语言指令及相机与关节观测 → VLA 推理 → 动作适配与校验 → 选定机械臂 → 反馈与评估。单臂闭环优先，随后双臂独立或交替，最后评估协作。LeRobot 与 RoArm-M3-S 适配、动作空间、时间基准、接口与部署边界待 VLA-002 验证。

## VLA-002.2 静态兼容性记录

路线 B。Waveshare 单臂采集与控制做基线，上游兼容版本负责 SmolVLA。先走本地数据和离线动作桥接，按测量决定适配器移植。独立或交替优先，联合控制留待验收。

## VLA-002.2-2 远程证据与历史版本核对

优先路线 B 的低改动方案。旧版单臂本地采集 → v0.3.3 离线读回、训练与推理 → 单臂动作边界验证。适配移植为中等工作量，需把旧六维张量桥接到新 Robot/Teleoperator 的字典接口，补配置注册、特征、相机、连接生命周期、角色、限幅和 fake 测试。双臂联合因固定六维和第二 Follower 空切片另立验收；独立或交替可以作为先行验证目标。上游接口见 [Robot](https://github.com/huggingface/lerobot/blob/v0.3.3/src/lerobot/robots/robot.py#L131-L168)。

## VLA-003 独立环境边界

ENV-002 用 Waveshare 采集，ENV-003 用固定 v0.3.3 运行 SmolVLA。两个源码均声明 v2.1，优先以本地单 episode 读回验证，不预先转换。4 GiB 先验收小批量单臂推理，CPU 为离线对照，云端微调保留为待授权路线。

## DAY-01 π0 目标架构

本地相机、关节反馈与任务文本 → 观测适配及通信 → 云端 π0 推理 → 本地动作校验与调度 → RoArm 控制。训练优先云端 LoRA，框架、checkpoint、协议和 chunk 接口待定。对照源码证据，单臂先校验六维关节顺序、单位和夹爪语义，双臂联合需另验收十二维数据和分臂控制。15 天累计云端 GPU 租赁上限 200000 KRW。上文 SmolVLA 路线保留为历史兼容性记录。见 [DAY-01 源码证据](daily_logs/2026-11-30.md)。

## VLA-SEL-005 云端接口候选

本地 Waveshare SDK 路径采用独立薄客户端，云端加载同提交的 Waveshare π0。请求携带相机与状态、task、采样时间、会话和序列号。返回已反归一化的动作、动作时距和原请求标识。先用单步 select_action 契约模拟，整段输出复用已读源码中的采样、裁宽及反归一化流程。会话隔离策略队列，复位时清空。客户端核验响应时效、长度、关节与夹爪单位和幅值，随后由本地控制层决定是否执行。厂商 LeKiwi ZeroMQ 示例为理解消息边界的参考，RoArm π0 远程服务待实现和验收。

## VLA-DEV-001 · DAY-01 工程框架

统一入口默认 MOCK。设备、帧契约、策略、动作控制、数据和远程服务各自独立。REAL 对象延迟构造 SDK，单次下发需控制器许可。当前云端入口仅回环，先采用单步 select_action。见 [模块索引](DEVELOPMENT.md)。

## VLA-DEV-002 · DAY-01

本地 ENV-002 CPU 与独立云端 CUDA 环境分开。正式 v2.1 数据验收通过独立带标记的合成入口，项目训练拒绝此标记。云端启动脚本继续固定回环。

## VLA-DEV-007 · 到货前集成

| 本轮任务 | 保留历史证据 | 本轮实验 |
| --- | --- | --- |
| 01 待办 | MAN-001–006、003.9、006 | 007 状态核对 |
| 02 RoArm/π0 契约 | 001、003.1–003.7、003.8 | 007.1 |
| 03 连续动作 | 001.9、003.5–003.6、006 | 007.2 |
| 04 设备 | 005 | 007.3 |
| 05 遥操作 | 005 | 007.4 |
| 06 采集 | 002.5、002.9 | 007.5 |
| 07 训练 | 003.4、005 | 007.6 |
| 08 系统演练 | 006 | 007.7 |
| 09 指标 | RESULTS、report | 007.8 |
| 10 备份 | 004.1、006、CP-001 | 007.9 |

007.1：ROS2 JointState 以名称关联 radian，固定驱动将 M3 按 base、shoulder、elbow、wrist、roll、hand 重排。六个确切名称见 HARDWARE。SDK degree getter 对 M3 feedback[4:10] 乘 180/π，ROS2 调用 radian ctrl。Waveshare LeRobot 状态是 follower 反馈，动作是已发送的 goal。夹爪模式、方向、零位、位置反馈精度与真实限位均待现场标定。固定官方 send_action 只更新 from_idx，未递增 to_idx，第二路 slice 可能为空。项目 ActionAdapter 按 i*6:(i+1)*6 切片。6D 部署序固定，双臂采用 left.<joint> 再 right.<joint>。

观测沿用 HWC uint8 RGB、六维或十二维 state、完整 task、Unix timestamp、观测序号和 session。OpenCV 路径 BGR→RGB；批处理为 BCHW float32 [0,1] 和 task 单字符串列表。相机字段与 checkpoint 匹配，固定官方 π0 做 resize/pad 与归一化，模型内部使用 [B,T,32]。官方 select_action 在采样后裁回部署 width、反归一化，再逐项出队。应用级 chunk 排列 [T,6] 或 [T,12]。训练统计需独立 JSON、SHA256、真实遥操作 provenance、数据版本、关节序和标定版本。拒绝缺失、非有限和 std < 1e-6，严格加载后再与模型统计比较。原始固定 π0 缺少真实绑定，保持未验证。

007.2：IDLE → OBSERVING → INFERRING → EXECUTING。队列已有动作时前两步检查和反馈照常，跳过新推理。STOPPED 是显式停止，ERROR 锁存失败状态。chunk ID 由 session:原观测序号确定，绑定任务全文。每次下发日志记录原 observation ID、动作索引、生成时间、过期时间、周期和单位。新 task 丢弃旧队列；新 session、异常、急停清空。FIFO 耗尽再使用新观测请求。每个 chunk 只重置一次固定版官方模型队列，按 n_action_steps 消费真实方法 select_action，未调用不存在的接口。TCP 新增 predict_chunk/health，旧 predict 可继续使用。队列动作之间探测远端活性。每项动作独立查反馈、眼前和前一目标步幅、限位、单位、时效。40 ms 是本次 MOCK 的最小间隔，包含开销的实测频率另算；相机 FPS、观测、推理、实际输出频率各自记录。真实频率待现场实测。软件停机不能撤回已发送动作，双臂不具硬件原子性。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

Vast.ai 为当前云端平台，AutoDL 和 RunPod 保留历史及备用。004.2 通用 π0 GPU 验收沿用 008.4，六维训练、绑定、真实通信及实机仍独立验收。

## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-011 · 路线 C 当前主线

路线 C 以经真实数据绑定的 π0 驱动 RoArm 为目标。Gazebo 无接触场景为本地接口和取消机制试验台。物理抓取专项为 DEFERRED，保留 009 的双侧预夹持与抬升失败证据。

Observation 的 HWC RGB uint8、实测状态、任务、墙钟、会话和序号继续共用。ObservationContext 追加来源、关节顺序、角度单位、相机设备名和原始采样纳秒。仿真时钟和真实采样单调时钟独立于 TCP 有效期墙钟。Gazebo 输入为 SIMULATION_DATA；现场 OpenCVCamera 已有 BGR → RGB，准备通过同一个 capture 入口提供经标定的 REAL_DATA。正式 π0 服务要求显式 REAL_DATA degree。旧未标记的本地 MOCK/诊断调用仍可使用。

六维采用 JOINTS，十二维按左臂、右臂排列并加前缀。absolute_joint_target 明确处理 radian/degree 和绝对/增量，增量相对于当前反馈。动作沿用 session/seq/TTL、位置与步幅门控。Gazebo 使用 GZ-FAST-009 的限速规划与单一 controller_manager 下的两个不重叠轨迹控制器，校验结果和目标误差。真实 SDK 仍采用经审定的绝对 degree 契约、实体锁、校准符号及偏移；速度和限位必须现场审核。

固定 Waveshare 的实际预处理在 CPU 复验。HWC → BCHW [0,1]，保持纵横比转 224×224，再映射 [-1,1]，实际 Tokenizer 验证 48/49 边界。真实方法将 6/12D 补至 32，内部 [1,50,32] 经过裁剪与反归一化，然后 FIFO。此轮采样器与统计为测试替身；正式反归一化沿用真实统计和 checkpoint 的严格绑定。
