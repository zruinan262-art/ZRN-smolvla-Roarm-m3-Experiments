## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[仍存局限及历史失败](outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/08_KNOWN_LIMITATIONS.md)

## DEMO-V1-BUGFIX-002 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

Scene B 蓝球曾在 move to place 与障碍物发生规划碰撞。蓝球、红圆柱和蓝圆柱也有附加净空拒绝。通过有限重规划、Scene B 专用布局和搜索余量解决。蓝圆柱、红球缩短最短逼近，实际碰撞和双重审计继续核对。

[专项报告及证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-002/REPORT.md)

## DEMO-V1-BUGFIX-001 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

原会话红圆柱三次 MTC 无解有 link5/OBJ-003 在途碰撞，另三次候选因 link5/OBJ-001 净空低于 2 mm 被拒绝。检测输出有独立断档。通过有界重新规划和无损 PNG 传输修复，保留真实失败记录与 450 ms 门限。MoveGroup/RViz 的关闭异常仍留档，ROS 图已清空。

[专项报告与证据](outputs/VLA-DEMO-001/DEMO-V1-BUGFIX-001/REPORT.md)

## PHASE-02-RECOVERY-005 · 2026-12-02

001.5-R.10–R.15 离线技术路线评审完成。现行首次 10 mm 无支撑载荷转移仍为 **BLOCKED**；准确暂停点为 **001.5-R.15 等待用户选择并授权**。优先评估 C（独立 J6 Effort），建议项目自有单轴控制器作为实施候选，已安装 Effort GripperActionController 仅可作为将来有安全监督的空载接口对照。B（位置加接触反馈）为备用。仍保留 D01-REV-001、方案 A 平面台、SeededJTC 与原始机械、夹爪和碰撞几何。J1–J5 继续使用已验收位置轨迹基线。

本轮只做离线审查、计算和归档。未切换控制接口，未启动仿真，未执行 Effort/Velocity、V2、GPU、实机、安装、上传、官方源码修改或 Git commit/push。GPU_PAUSED_BY_USER。001.5-R.16–R.19 已制定但未授权、NOT_RUN。未进入 001.2 或 PHASE-03。

[实验与设计](demo/EXPERIMENTS.md) · [暂停点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-004 · 2026-12-02

保持 D01-REV-001、方案 A 平面台面、SeededJTC、官方原始机械结构与 0.6 rad/s J6 稳态/差分保护。001.5-R 历史分析、坐标系修正、空载对照及微量起抬证据已归档。两条空载轨迹代入原相同的手臂目标、时长与 J6 保持值均通过。空世界移去台面与球体，异常范围收敛至带球接触、桌面约束或直接位置写入的耦合，精确归因未定位。

20 mm 加深组历史预夹持的球侧固定/运动压向力约 0.02594/0.01683 N。坐标及符号统一后，两侧竖直合力 −0.00855 N，桌面 +0.10567 N。此时主要由桌面提供承载。保留 10 g 和原摩擦配置。详见新证据 LOAD_MECHANISM.md。

**BLOCKED：首次 10 mm 无支撑载荷转移。** 继续保持 GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码或结构均未在本轮授权。未进入 001.2 与 PHASE-03。

[实验与结果](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md)

## PHASE-02-RECOVERY-003 · 2026-12-02 当前状态

采用 D01-REV-001 方案 A，保护 RECOVERY-002 的 SeededJTC、地面下移 2 mm、定时轨迹和逐物理步速度门控。控制器启动验收结论保留。重新计算的 30、24、20 mm 姿态均在台面通过无接触下探及 ≥1 仿真秒连续双侧接触，其中 30 mm 左右位置均有实测。球体仍由台面支持。

当前 **BLOCKED / 001.4.7 → 001.5 的首次 10 mm 悬空诊断**。首次起抬的 J6 逐物理步差分超限，均确认取消。30 mm 延长起抬至 6.7 仿真秒仍超限。无有效抬升，后续 30/50/100 mm、3 仿真秒保持、自然释放与正式验收尚未执行。没有进入 001.2 或 PHASE-03。

本轮仅本地隔离仿真，保留官方原始夹爪、运动链和碰撞几何。GPU_PAUSED_BY_USER。V2、云端、实机、安装、上传、Git commit/push、修改官方源码和更换控制路线均不在本轮授权内。

[实验](demo/EXPERIMENTS.md) · [恢复点](demo/NEXT_TASK.md) · [SeededJTC](demo/physics/SEEDED_JTC.md)

## PHASE-02-RECOVERY-002 · 2026-12-02 当前状态

001.4.3-R 启动与低幅轨迹恢复验收通过。项目自有 SeededJTC 在控制器激活时将最新 position state 预填到已借用的 position command，再调用原 JTC。安装的 GazeboSystem、controller_manager 和 JTC 源码及官方 RoArm-M3 结构保持。采用空世界 2 mm 地面修正，在三个独立启动各通过 ≥5 仿真秒稳态，低幅完成和取消回执通过。两种方案 A 完整平面场景均通过独立整机无目标稳态；继续使用 D01-REV-001。现场备用控制路线未启用。

整机稳态和低幅控制的通过范围由证据限定。原 0.4 秒开夹出现原生位置差分超速，两次均确认取消。按物理步差分重新计时后开展接近对照。完整抓取状态见该回合实验档。保持 GPU_PAUSED_BY_USER，未进入 001.2 或 PHASE-03。V2、云端、真实机械臂、安装、上传、Git commit/push、修改官方源码与几何均未授权。

## 机制与故障记录

- **BUG-001**：底座与地面初始接触后出现早期超速。下移地面 2 mm 已通过空世界及两场景整机静止诊断，基座世界 Z=0.0701 m，漂移小于 1 nm。完整物理抓取验收仍未完成，保留诊断修正状态。
- **BUG-002**：控制器接管位置跳变。F 组在 JTC 激活邻近的 1 ms 间隔出现 J3 −13.3886 rad/s 位置差分，而该样本原生 J3 速度字段约 +0.0484 rad/s。源码链为 read → 已活动控制器 update → manager 切模式和激活 → GazeboSystem write。JTC 激活可选择状态并排入 hold，但要等其后续 update 写入位置命令。旧命令在这一间隙仍可被消费。项目 SeededJTC 激活前写入当前值，通过启动/低幅验收，解除 001.4.3-R 接管阻塞。官方首条硬件写入时刻仍未直接观察。
- 三次独立冷启动各 5 仿真秒验收通过，另在新冷启动完成低幅 J6 +0.015 rad。Action 状态 4，误差约 0.0000503 rad。第二目标 +0.025 rad 发出后取消，回执接受、终态 5，随后观测 0.8 仿真秒，旧目标无继续执行。
- Scene-001/002 30 mm 平面双球，采用原固定基座与 2 mm 地面修正，各通过 5 秒稳态、桌面碰撞正对照与静止球心检查。台面尺寸、球初始状态和基座坐标未随地面改变，原始和当前场景参数已保存。
- 精确版本、函数、行号见 PHASE-02-RECOVERY-002/SOURCE_AUDIT.md。六轴、ROS2 参考、接口归属、启动日志和物理试次见 timeline.jsonl 与逐组证据。此轮均为 DIAGNOSTIC_ONLY。

[恢复点](demo/NEXT_TASK.md) · [故障与实验](demo/EXPERIMENTS.md)

# 故障与验证缺口

VLA-001-02 中 nvidia-smi 查询退出 255，NVML 被系统阻止；/dev/dxg 不可见，GPU/CUDA 动态支持未验证。常见环境工具与部分 Python 包未发现，详见 [环境盘点](ENVIRONMENT.md)。风险见 [安全档案](SAFETY.md)。

## VLA-002.2 静态兼容性记录

第二 Follower 切片为空，声明固定六维；mock 字段未控制 SDK 构造；默认录制上传；构造可能开串口；默认相对动作限幅为 None。另记录补充远程 refs 查询的 DNS 失败与 Wiki 403。详情见 EXPERIMENTS.md。

## VLA-002.2-2 远程证据与历史版本核对

补充风险：旧数据记录浮点目标但下发 int32；默认时间戳可能是合成值；转换器可能移动目录、默认上传；历史版本依赖解析、GPU 和模型检查点均未验证。

## VLA-003 环境准备故障


## VLA-SEL-005 Waveshare First 风险

旧模型 ID 重定向到 pi0_old，当前配置字段与 Waveshare schema 有差异，权重 revision、键、归一化覆盖与 tokenizer 待验收。Waveshare 推理入口缺少 task，第二 follower 动作切片为空，元数据固定六维。录制默认上传且相对限幅默认为空。视频编码依赖 FFmpeg/libsvtav1，当前 PATH 未找到 ffmpeg。local_files_only 不能覆盖 metadata 的所有 Hub 回退。云端 BF16、显存、远程超时、队列复位、数据传输成本及 200000 KRW 租赁上限待验收。见 [DAY-01](daily_logs/2026-11-30.md#vla-sel-005-waveshare-first)。

## VLA-DEV-001 · DAY-01 工程框架

首次测试中 torch 替身不能处理张量除法，改用支持运算协议的 MagicMock 后通过。IPv4 socket 创建返回 EPERM，进程内 JSON 回环替代通过。真实 TCP 保留独立测试。ENV-002 缺少模型依赖，训练预检拒绝缺 checkpoint revision 与数据集。SDK 实际精度、运动单位和顺序下发部分失败待现场验收。

## VLA-DEV-002 · DAY-01


## VLA-DEV-002.2 · 长期授权后复验

公共 DNS 复测 getent 退出 2、curl 退出 6。IPv4 socket 在 bind 之前返回 EPERM。只有沙箱内故障已证实；宿主对照命令被自动审批拒绝。pip resolver 引导退出 1，FFmpeg apt 模拟退出 0，实际 sudo 未启动。

## VLA-DEV-002.4–002.5 · 2026-11-30 运行复验

- 首次 `scripts.check_runtime` 退出 2，Waveshare π0 的导入链缺少 pytest。ENV-002 安装 pytest 9.2.0，并将该依赖加入项目安装脚本。重跑退出 0。
- 首次合成视频和图像验收均退出 2。固定 Waveshare 的 `add_frame` 会拒绝显式 Python float 时间戳。合成数据使用官方 API 按 FPS 自动生成时间戳，重跑两种模式均退出 0。生产 `DatasetAdapter.write_episode` 传入自采时间戳的分支仍需独立修复及采样时序验收。
- torchvision 0.22.1 对视频接口发出弃用提示。本次固定该版本和 PyAV 17.1.0，AV1 视频保存及解码实测通过。

## VID-007 与 VLA-DEV-002.9、003 · 2026-11-30

- BtbN preset 10 实际发出视觉伪影警告，备用版本仅通过功能测试，真实采集质量待评估。
- 生产适配器沿用过显式 float 时间戳。现由官方 API 生成每段媒体时间，采样时间只做写前预检。真实收集时仍需测设备时钟和同步误差。
- 匿名访问固定 tokenizer 配置 HTTP 401。需获得 Google 仓库许可，并由用户在私有终端填充专用缓存。
- 当前 ENV-002 为 CPU wheel。严格 readiness 退出 2，NVML 工具退出 255 并报告 OS 阻止 GPU 访问。未据此推断实体 GPU 不支持 BF16，实际云端环境待验。
- 空 checkpoint 配置运行 load_model --preflight 和云端启动各退出 2，确认无权重时不能报告加载成功。

## VLA-DEV-003.8–003.9 · 2026-11-30

`fetch_pi0 --verify-only` 退出 2，因为大型权重尚未得到下载授权。Hub 的 HEAD 302 为固定下载地址重定向，未跟随读取权重。 `check_tokenizer` 退出 2，专用缓存未准备。已归档用户授权、私有 token 和缓存检查步骤。合成夹具验证本地入口，以上两个真实阻塞仍然有效。

## VLA-DEV-006 · 2026-11-30

新增单调时钟采样列表在首次回归遗漏 append，38 项执行报告 10 个错误（含 subtest）。补上追加后 40 项通过。003.9 已授权 SDK 身份校验成功，受限文件 HTTP 403，真实 tokenizer 未验收。按用户要求不轮询或重复登录。


VLA-DEV-007：开发中静态检查发现 TCP JSON 反序列化动作值为 list，而反馈为 tuple，等值比较前改为 tuple。综合验收无失败。训练预检退出 2 为资源门槛生效，MAN-003 保留外部阻塞。历史 003.8 ENOMEM 通过复用低内存文件头检查路径处理。

## VLA-DEV-008 · 本地门控与训练统计差异

- 官方固定 prepare_language 的 padding 不截断，长单句可得 363 token。项目适配器现明确拒绝超过 48 token，计入 BOS 与换行，拒绝空白指令；两个缓存文件必需。
- 原始 base 本地加载命令退出 2，原因是 CPU wheel 无原生 BF16 CUDA。RoArm 默认预检退出 2，原因是未填写已核实检查点和 revision。两者均为预期门控，未实例化模型。
- 固定官方 train.py 传 dataset.meta.stats，单独使用 --dataset.episodes 可能把验证 episode 纳入归一化统计。须落实 TRAINING 中的训练统计来源和新统计键审计后再做真实微调。
- 本轮 unittest 使用独立可写 HF_DATASETS_CACHE 与 HF_HOME，避开历史只读缓存错误。

## VLA-DEV-004.2 · Vast.ai 停机准备（2026-11-30）

部署审阅发现旧报告中的 cuda_reserved 是当前值。已增加 cuda_peak_reserved，CPU/替身专项通过。隔离 Tokenizer 恢复读取时 Transformers 发出旧缓存提示，真实本地快照加载和专项退出 0。环境路径、镜像 FFmpeg、GPU/BF16 和显存余量尚待首次云端验收。

## VLA-DEV-004.2.1 · 正式实验门控（2026-11-30）


## SSH-006–008 · 00000000 与正式 GPU 暂停点


## VLA-DEV-004.2 · FAST 实际验收（2026-11-30）

Git LFS smudge 在无关测试资产处失败，并留下不完整 worktree。保留原对象库，以 GIT_LFS_SKIP_SMUDGE=1 建立 detached worktree；安装时同样对 git archive 生效。无约束依赖回溯超时后，用 A 包已审阅版本锁排除 CPU torch/torchvision、PyPI/PyTorch 与 fast-deps 约束，安装通过。权重传输瓶颈留待可在累计窗口内完成的已授权通道。

## VLA-DEV-004.2.3 · FAST-003B/004 实际验收

首次下载命令因容器没有 /usr/bin/time 退出 127，尚未下载。改用 Bash time 后完整下载及校验通过。16 MiB 测速仅作可行性估算，不能代替 SDK 实际吞吐。

## DAY-01 收尾 · CLOSE-001–006

未解决项为平台停机状态缺证据、跨停机持久化未验、累计运行和费用待核，以及 RoArm 六维特征/真实统计与控制适配缺实际验收。先前 SCP、Git LFS 与依赖解析问题保留历史，DAY-01 收尾无新增运行错误。

## DAY-02.04 / DAY-03 门控

初次沙箱 Windows OpenSSH 遇 WSL vsock 拒绝，运行既有授权工具时经沙箱审批恢复。GPU 预检 100% 且无可见 PID，探针期间利用率回落，原先原因未知，未终止任何未知进程。探针结束后的 143 是经核验发送 SIGTERM 的预期结果。DAY-03 训练与部署预检退出 2，分别指出缺真实数据与本地绑定 checkpoint，并保持安全门控。


## DAY-CLOSE-20261203 · 收尾与暂停

保留 XY 偏差、关停异常、DDS 权限、阶段反馈、离散检测及 Mock 局限。

PAUSED_BY_USER / GPU_PAUSED_BY_USER。恢复点 OFFICIAL-009-UI-001.8，WAITING_USER_VERIFICATION。OFFICIAL-009-B NOT_RUN，XY 专项仍 OPEN。[收尾记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261203/KNOWN-ISSUES.md)。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。失败、中断与修复见收尾实验档案，原问题均保持 OPEN。[收尾总览](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。

## OFFICIAL-011 · 2026-12-04

隔离构建路径、ROS BoundedVector 转换、初次 RViz 首帧等待和观察日志审计已修复。
最终验收会话关停时 MoveGroup 与 RViz2 均退出 -11，关闭后的 ROS 域 98 图为空。
仍保留 XY 放置偏差、超时、异常关停和 DDS 隔离遗留项。
详情 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-011/ERRORS.md`。

## OFFICIAL-012-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-011.7 恢复，前一阶段用户独立界面验收仍未执行。采用独立透视软件渲染
和 OpenCV 二维检测。OFFICIAL-012.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
V01–V14 通过，最终证据为
`vla_project/outputs/VLA-DEMO-001/OFFICIAL-012/run-BIFYRb/`。
178 张评分图像、316 次匹配、零漏检、零误检。首轮证据不齐与关停异常已归档。
本轮无运动、实机、Gazebo 或云端 GPU。现停在 OFFICIAL-012.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER，OFFICIAL-013 未启动。

## OFFICIAL-013-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-012.8 COMPLETED / DEVELOPMENT_VERIFIED 恢复。OFFICIAL-013.1–.8
COMPLETED / DEVELOPMENT_VERIFIED。最终 L01–L15 全通过，147 张正式评分图像、
289 个有效世界中心估计、5 个预期 UNKNOWN，漏定位和误定位均为 0。
整体 XY 均值 0.526 mm、RMSE 0.655 mm、P95 1.070 mm、最大 1.235 mm。
实际证据在 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-013/run-AX2ORh/`。
首次失败与修复保存在同阶段 ERRORS.md。VIS-001.1–.8 为工程知识条目，
个人学习进度仍未登记。项目暂停于 OFFICIAL-013.8，PAUSED_BY_USER /
GPU_PAUSED_BY_USER，OFFICIAL-014 未启动。历史独立界面验收状态保留。

## OFFICIAL-014-FAST-TRACK-001 · 2026-12-04

从 OFFICIAL-013.8 恢复。OFFICIAL-014.1–.8 COMPLETED / DEVELOPMENT_VERIFIED。
合成视觉引导本机 Mock 完成十次指定抓放和 S01–S18；第一、第二连续顺序、独立新位置、
量化误差和安全拒绝记录见 `vla_project/outputs/VLA-DEMO-001/OFFICIAL-014/REPORT.md`。
分批证据、失败和修复记录悉数保留。视觉释放位置使用实际附着变换与具时序的反馈 FK。
最终 ROS 域 101 清空，关停异常及历史用户验收缺项保留。项目暂停于 OFFICIAL-014.8，
PAUSED_BY_USER / GPU_PAUSED_BY_USER。DEMO-V1 仅准备计划，未开始最终验收或 π0 推理。

## DAY-CLOSE-20261204-PM · 2026-12-04

用户明确要求下午收尾。OFFICIAL-011.1–.7、012.1–.8、013.1–.8、014.1–.8
保留 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-010–014 共 8,295 项冻结证据
重新核验通过；014 三会话十轮指定抓放及 S01–S18 已离线逐项核实。
保留历史用户验收状态、失败与关停问题。VIS-001.1–.8 与 HUM-030 原编号保留，
工程验证与个人学习分别登记。域 98–101 未发现业务端点；目标状态 UNKNOWN。
暂停点 OFFICIAL-014.8，PAUSED_BY_USER / GPU_PAUSED_BY_USER。
NEXT_TASK 为 DEMO-V1 最终验收准备。最终验收、录制和 π0 VLA 推理未启动。
收尾证据 `vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261204-PM/`。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

已知局限仍开放：Mock/合成RGB非实机或π0推理；有限重规划保留58次非预期规划/审计失败与1次视觉预检失败历史；Scene C 7次预期拒绝另计；1mm附加净空等参数仅用于Mock；MoveGroup/RViz历史关停异常未修复。
