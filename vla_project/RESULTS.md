## CLOSE-001 · Demo V1 Final Archive · 2026-12-08

CLOSE-001 / COMPLETED · DEMO-V1 / FROZEN · NEXT_TASK / CLOSE-002 — English Technical Report

[三项实验结果](outputs/VLA-DEMO-001/DEMO-V1-FINAL-ARCHIVE-001/04_EXPERIMENT_RESULTS.md)

# 成果与评估

待完成。登记任务、试次、成功率、推理延迟、控制阶段、失败类别、证据链接以及 3–5 分钟 Demo。初始化阶段不登记硬件成果。

## VLA-DEV-006 · DAY-01

40 项本地综合测试通过，含原 29 工程、2 Acquisition 和 9 运行契约。两帧短 AV1 真实软件编码/解码通过。6/12 维采集及双语数据例均为合成，localhost TCP 为 MOCK。真实模型全量加载、GPU/BF16、训练、实机仍未验收。AutoDL 当前支出 0 KRW。

VLA-DEV-003.8 固定真实权重文件已经下载和验证，777 个 F32 张量，3501372176 个存储元素。见实验档案及权重清单。完整前向加载仍待云端。

VLA-DEV-007：50 项通过。localhost 连续单臂、双臂各 9 动作和 4 chunk，MOCK Leader/Follower 9 动作。数据质量通过合成读回，训练预检正确拒绝当前缺资源配置。无真实模型/硬件指标。


## DAY-01 · 性能验收

证据来自现有回传归档的独立恢复目录。原始 π0 以 SYNTHETIC_TEST 合成输入运行五次，输出均为有限 float32 [1,50,32]，每轮去噪 10 次。六维动作绑定、真实 RoArm 抓取成功率和真机评估均未验收。

### PERF-001 · 五轮真实 CUDA 采样

| 轮次 | 采样时间（s） | 最小值 | 最大值 | 均值 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0.520520 | -1.298016 | 0.117825 | -0.086806 |
| 2 | 0.289000 | -1.192984 | 0.515846 | -0.057187 |
| 3 | 0.267450 | -1.181828 | 0.381086 | -0.042287 |
| 4 | 0.273993 | -1.221803 | 0.512194 | -0.049848 |
| 5 | 0.270568 | -1.201351 | 1.029840 | -0.024573 |

采样包含 CUDA 同步，统计归约在计时之后。首轮 0.520520 s，第 2–5 轮中位数 0.272280 s，全五轮均值 0.324306 s。一次 strict 加载 71.772884 s，排除下载及入口之前的文件校验。缺键/多余键为 0/0，运行时实测共享 embedding，唯一参数元素 3,501,372,176。五轮用于短时验收，未测端到端控制时延或长期稳定性。[逐轮原始日志](outputs/VLA-DEV-004.2/fast-003b/restored/logs/fast-004-base-inference.log)

### PERF-002 · GPU 与进程 CPU 内存

| 阶段 | 峰值 allocated（B / GiB） | 峰值 reserved（B / GiB） |
| --- | ---: | ---: |
| strict 加载 | 14,008,224,256 / 13.046 | 14,266,925,056 / 13.287 |
| 推理五轮最大值 | 7,592,919,552 / 7.071 | 14,277,410,816 / 13.297 |

PyTorch allocated/reserved 使用各自的 peak 计数器。nvidia-smi 每秒设备级采样，共 90 条，最大 14,100 MiB；其口径与 PyTorch 峰值不同。进程 Linux 最大 RSS 26,071,404 KiB（24.864 GiB），覆盖整个加载与推理进程，未单独测每阶段 CPU RSS。[显存采样](outputs/VLA-DEV-004.2/fast-003b/restored/logs/fast-004-gpu.csv) · [加载与进程统计](outputs/VLA-DEV-004.2/fast-003b/restored/logs/fast-004-base-inference.log)

### PERF-003 · 权重传输性能

| 通道 | 实际测量 | 吞吐（十进制 MB/s） |
| --- | --- | ---: |
| Windows SCP | 部分文件区间增长 13,238,272 B / 36 s；最终保留 82,378,752 B | 0.368 |
| 云端匿名 HTTP Range | 16,777,216 B / 4.293615 s，HTTP 206 | 3.907 |
| Hugging Face SDK 云端直下 | 完整 14,005,620,648 B / 202.442278 s | 69.183 |

SCP 为部分窗口实测，约 10.55 h 为当时推算的剩余时间。SDK 下载加流式校验共 212.870395 s。三条数据来自不同通道、请求长度和计时窗口，作为本次路线选择的证据。SDK 完整文件 SHA256 为 229db1ecbab7025e02a6bc7e251dce6ca2a8102351b78ada462d2a5a46440b72。旧 SCP partial 单独保留。[SCP 采样](outputs/VLA-DEV-004.2/fast-20261130/stages.txt) · [Range 记录](outputs/VLA-DEV-004.2/fast-003b/restored/logs/fast-003b-speed.log) · [SDK 清单](outputs/VLA-DEV-004.2/fast-003b/restored/outputs/fast-003b-weight-inventory.json)

## DAY-02.04 · 真实 π0 SSH 回环探针

单次 strict 76.204 秒，ready 81.119 秒。五轮输出均为有限 float32 [1,50,32]，原始 6400 字节。首轮 CUDA 781.197 ms，热轮中位 272.784 ms，端到端中位 732.531 ms、最大 1341.670 ms。设备峰值 14100 MiB。数值、帧大小、逐轮延迟、GPU 和异常结果见 outputs/DAY-02/04-raw-cloud。该性能仅为原始动作块生成与传输。

DAY-03 的单臂与双臂 chunk 和单臂 Leader 仅使用 MOCK，均为 9 周期、无重复下发、STOPPED。报告见 outputs/DAY-03。

## DAY-CLOSE-20261204 · KST 12 月 3 日夜间至 12 月 4 日凌晨

现行状态 PAUSED_BY_USER，暂停在 OFFICIAL-010.7 COMPLETED / DEVELOPMENT_VERIFIED。OFFICIAL-009-UI-001.8 保持 EVIDENCE_INCOMPLETE，OFFICIAL-009-B.7 为 COMPLETED / USER_VERIFIED，UI-002.1–.4 开发通过，UI-002.5 USER_ACCEPTANCE_SKIPPED_BY_USER。OFFICIAL-011 仅登记计划，GPU_PAUSED_BY_USER。[收尾总览](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/SUMMARY.md) · [实验及失败记录](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/EXPERIMENTS.md) · [下一阶段](outputs/VLA-DEMO-001/DAY-CLOSE-20261204/NEXT_TASK.md)。


## CLOSE-001.VERIFY · Demo V1 补充归档校验 · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION。
最终视频已完成；固定开发基准为 DEMO-V1-BUGFIX-002 / `ceeda4f440eba004cb675a566b88c5091695d7a4`。成片与完整原片元数据、SHA256及全片软件解码通过，BUGFIX-002 的 6,308 项证据本轮重新校验全部通过。
本条是归档结果，不覆盖原始开发失败、用户验收缺项或个人学习进度。未重跑实验、启动ROS/GPU、上传、提交或push；未修改实验功能及原片。
归档索引：`vla_project/outputs/VLA-DEMO-001/CLOSE-001/`；完整双视频/源码/历史证据归档：`F:\Robot_Videos\Demo_V1\CLOSE-001_Demo_V1_20261208`。最终副本状态以该目录 `VERIFICATION.json` 为准。

EXP-001 Vision-Guided Pick and Place；EXP-002 Automatic Object Sorting；EXP-003 Obstacle Avoidance。前两项本轮不重跑；BUGFIX-002 仅做冒烟。EXP-003 既有最低开发验收为 Scene A 一次、Scene B 四物体分别通过、Scene C 拒绝/复位及 Stop/Reset 通过；不能推断首轮成功率。详见归档 ARCHIVE-REPORT.txt 与 BUGFIX-002 原报告。

已知局限仍开放：Mock/合成RGB非实机或π0推理；有限重规划保留58次非预期规划/审计失败与1次视觉预检失败历史；Scene C 7次预期拒绝另计；1mm附加净空等参数仅用于Mock；MoveGroup/RViz历史关停异常未修复。
