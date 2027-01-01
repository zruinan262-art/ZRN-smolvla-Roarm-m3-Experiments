# 最终展示报告框架

## 1. 项目背景与目标

待补充，链接当日证据及相关档案。

## 2. 硬件

待补充，链接当日证据及相关档案。

## 3. 开发环境

待补充，链接当日证据及相关档案。

## 4. ROS2 学习

待补充，链接当日证据及相关档案。

## 5. SDK 分析

待补充，链接当日证据及相关档案。

## 6. 系统架构

待补充，链接当日证据及相关档案。

## 7. 数据采集

待补充，链接当日证据及相关档案。

## 8. VLA 原理

待补充，链接当日证据及相关档案。

## 9. 训练及微调

待补充，链接当日证据及相关档案。

## 10. 推理与部署

待补充，链接当日证据及相关档案。

## 11. 双臂实验

待补充，链接当日证据及相关档案。

## 12. 性能评估

待补充，链接当日证据及相关档案。

## 13. 故障解决

待补充，链接当日证据及相关档案。

## 14. Demo 成果

待补充，链接当日证据及相关档案。

## 15. 附录

待补充，链接当日证据及相关档案。

每日在 [daily_logs](../daily_logs/) 保存日期、DAY 与实验编号、实际命令及退出状态、截图、代码路径或版本、输出、失败与结果。截图与图表归入 figures，视频归入 videos，附录链接 [历史学习索引](../../archive/learning_records/INDEX.md) 和 [项目实验](../EXPERIMENTS.md)。

## VLA-002.2 静态兼容性记录

### 官方资料索引

- VLA-REF-001 [Waveshare LeRobot](https://github.com/waveshareteam/lerobot)
- VLA-REF-002 [RoArm-M3 AI Kit](https://www.waveshare.com/wiki/RoArm-M3-AI-Kit)
- VLA-REF-003 [Waveshare Install Environment](https://www.waveshare.com/wiki/Install_Environment)
- VLA-REF-004 [Hugging Face LeRobot](https://github.com/huggingface/lerobot)
- VLA-REF-005 [Hugging Face SmolVLA](https://huggingface.co/docs/lerobot/main/smolvla)

VLA-REF-002 和 003 本次返回 HTTP 403。技术结论以本地 Waveshare 固定提交 `39be85cdae8652aff83336e45f18e65693721f92` 为依据。采用路线 B，详见 [兼容性对照与技术路线](../EXPERIMENTS.md#vla-0022-waveshare-lerobot-获取与兼容性检查)。

## VLA-002.2-2 远程证据与历史版本核对

已归档 GH-005、GH-006、GH-007 的用户报告与本地 Blob 核对，参见 [实验](../EXPERIMENTS.md#vla-0022-2-远程证据与历史版本核对)。推荐先验收上游 v0.3.3 的原生 SmolVLA 与 v2.1。备选为 v0.4.4 的本地转换。证据 [历史数据加载器](https://github.com/huggingface/lerobot/blob/v0.3.3/src/lerobot/datasets/lerobot_dataset.py#L72)、[历史模型配置](https://github.com/huggingface/lerobot/blob/v0.3.3/src/lerobot/policies/smolvla/configuration_smolvla.py#L23-L43)、[v3 转换器](https://github.com/huggingface/lerobot/blob/v0.4.4/src/lerobot/datasets/v30/convert_dataset_v21_to_v30.py#L408-L475)。

## VLA-003 开发环境证据

[版本、设备、标准 venv 和安装计划](../ENVIRONMENT.md)及[命令与实验结果](../EXPERIMENTS.md)。展示中区分 GPU 驱动可见、PyTorch CUDA 运行和模型实际显存验收。

## 2026-11-29 日报与展示证据

[日报](../daily_logs/2026-11-29.md)关联历史迁移、ROS2/SDK、GitHub 接入、版本锁定、GPU 与 venv 验收。第 3 章引用环境实测，第 4、5 章引用课程与 SDK 静态证据，第 6 章引用路线，第 15 章引用日报与原始实验。训练、部署及 Demo 成果待补录。

## 2026-11-30 DAY-01 模型选型与源码证据

第 3、6、8、9、10、11 章引用 [DAY-01 源码证据](../daily_logs/2026-11-30.md)。第 1、15 章引用 [决策与任务索引](../MODEL_SELECTION.md)。主模型为 Physical Intelligence π0，SmolVLA 为备选，ACT 为非 VLA 对照。15 天云端 GPU 租赁预算上限为 200000 KRW。实际训练、远程推理及双臂实验待录入。

## VLA-SEL-005 Waveshare First

第 3、7、9、10、13 章引用 [DAY-01 框架静态证据与候选命令](../daily_logs/2026-11-30.md#vla-sel-005-waveshare-first)。区分厂商 ACT 教程、仓库 π0 代码示例、HF checkpoint 元数据与项目的运行验收。

## VLA-DEV-001 · DAY-01 工程框架

第 6、7、10、11、13 章引用 [模块索引](../DEVELOPMENT.md)与 [接入手册](../HARDWARE_ONBOARDING.md)。MOCK 结果、实际 TCP 跳过、真实 π0 和设备待验收分别展示。

## VLA-DEV-002 · DAY-01

第 3、7、9、10、13 章引用 [运行环境恢复说明](../RUNTIME_SETUP.md) 与 [DAY-01 日报](../daily_logs/2026-11-30.md#vla-dev-002-运行环境建设)。区分 ENV-002 MOCK 实测与正式依赖、TCP、官方数据和模型的未验收项。

## VLA-DEV-002.2 · 长期授权后复验

运行环境阶段追加长期授权与受限执行器故障证据。引用 [运行环境](../RUNTIME_SETUP.md) 和 [DAY-01](../daily_logs/2026-11-30.md)。

## DAY-01 · 002 本地验收与 003 前置检查

固定 Waveshare / LeRobot v2.1 合成视频验收、生产采集时序夹具、FFmpeg 本地与备用版本以及 π0 准备证据见 [实验档案](../EXPERIMENTS.md)。真实机械臂数据采集、真实权重加载、实测推理延迟和 CUDA 显存均须在相应授权到位后另行验收。本轮费用为 0 KRW。

## 003.8–005 阶段结果

固定 π0 权重下载前检查、双语离线检查入口、云端费率及资源回收方案和单臂到货清单已准备。两项合成回归通过。真实权重、tokenizer、CUDA、实际推理和实机仍未验收。云端实际费用 0 KRW。

## DAY-01 · 本地综合与 AutoDL 准备

MAN 证据、003.8 固定权重及 006 逐项结果见 [实验档案](../EXPERIMENTS.md)。前置测试中合成和 MOCK 证据分开记录。AutoDL 候选、传输及关机/恢复方案见 [部署](../DEPLOYMENT.md)。真实推理、训练、现场运动和 Demo 尚待验收，实际云端支出 0 KRW。

真实 π0 文件级验收已通过。实际严格加载、RoArm 统计和传感器绑定、离线真实推理及实机任务仍为后续实验。

## VLA-DEV-007.8 · 评价指标

trial_metrics.csv 是空白模板。抓取成功为物体离开初始表面并在预先声明的稳定观察窗内持稳。放置成功为物体被释放并稳定留在指定托盘内；完整成功要求同一次试验满足两者并遵守任务条件。任一比例须同时报告分子和总试验数，另记耗时、尝试、掉落、安全停止、失败原因和视频。MOCK 输出仅用作数据示例，无真实成功率。

性能按同机单调时钟记录采图、关节读取、预处理、往返 RTT、推理、动作周期和端到端耗时；记录 chunk 步数、每秒执行数、GPU 峰值、数据集帧数和训练墙钟。对相同口径的样本报告均值、中位数与 P95。本机演练 cycle_ms 包含采集、通信和模拟执行，排除人为 sleep；无法代表真实 π0 延迟。跨机单向延迟需时钟同步验证。
