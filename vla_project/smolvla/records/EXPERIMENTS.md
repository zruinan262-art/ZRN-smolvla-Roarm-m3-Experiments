# SMOL-004 实验记录

## DAY-CLOSE-20261218-001 · 2026-12-18 KST · 已收尾，停止自动推进

[训练准备、M1 及 RX03～RX08 汇总](../../daily_logs/2026-12-18.md) · [下次恢复](../../NEXT_TASK.md)。正式训练样本 0 条。54 份完整静态应答，RX07 实测 5.256 Hz，RX08 配对 53/100。调度修正离线 10.003 Hz，实机待验证。

## SESSION-HANDOFF-20261217-001 · 2026-12-17 22:18 KST

[M3S-SMOL-TRAIN-002.7-M1](../../m3s/records/M3S-SMOL-TRAIN-002.7-M1.md) · 10 Hz 已选定。RX01 身份预检停止，RX02 未启动，未获得实际串口数据。当前为 [只读交接](../../../RESUME.md)。

## M3S-SMOL-TRAIN-002 · 2026-12-17 21:25 KST · OFFLINE_PREP

[统一验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/验收报告.html) · [电脑示教台](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/reports/mock-20261217T113539Z/index.html) · [封存证据](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/manifests/mock-20261217T113539Z/acceptance.json)。批次 mock-20261217T113539Z，SYNTHETIC_TEST。拖动观察 526 对图像和六轴，实际发送目标 0 条。独立模拟重采与对照集分别回读 526 帧，数据无 READY。三份 Rerun、23 项测试、6 组界面检查及重启复核均通过。297 项文件已校验，源码与清单见同批次 manifests。未训练，未租 GPU，Action Adapter LOCKED。待真实目标与图像、状态、回执可追溯后，仅考虑动作专家 .lm_expert.。

## M3S-SMOL-TRAIN-001 · 2026-12-17 20:15 KST · OFFLINE_PREP

[统一验收](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/验收报告.html) · [中文回放](/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-001/reports/prep-20261217T101359Z/index.html) · [代码与命令](../offline_prep/README.md)。历史 PARTIAL_DEMO，ACTION_LABEL_UNAVAILABLE。LeRobot v3 合成 540 帧独立读回，Rerun 4 份，TensorBoard 9 条合成指标。实拍五帧用迁移权重只读预检，均 REJECT_LOCKED。两次零更新检查点恢复最大差 0。真实 READY 为 0，默认基座缺五项，CUDA 峰值未测。未开始训练，未改原环境、旧模型或硬件。Action Adapter LOCKED。

## M3S-PHONE-001-SHADOW · 2026-12-17 KST · 本地单摄旁观

[手机实验档案](../../m3s/records/M3S-PHONE-001.md) · [5 份输入与预测核对](/mnt/f/VLA_Resources/SmolVLA/outputs/M3S-PHONE-001/phone-3fImHJ4k/review/model-comparison.json)。模型固定 e5c7ba30，Front 1080p 取正式 ROI。5 次真实观测的图像与六轴接收时差绝对值最大 16.10 ms，哈希与原状态核对通过。每次 [1,50,6]，全部有限。第 501 和 505 组实测开度参考角由 79.8° 收至 37°，后续保持。第 505 组诊断预测仍向更小的第六维变化。源数据集动作和 S 型号映射未经验证，不能将数值当作实机安全目标。没有用户后续成功抓放时的配对输入。训练未启用，Action Adapter LOCKED，电脑动作命令为零。

Episode 0 帧 0、211、423 均完成真实数据 CPU 推理。资源、命令、逐帧耗时和产物见 [验收报告](REPORT.md)。原始观测及动作保存在 F 盘 outputs/SMOL-FAST-TRACK-001 中。

## SMOL-FAST-TRACK-002

SMOL-006.7 / SMOL-007.2 使用两路静态合成图像和真实微调权重进行非执行 CPU 推理。动作及拒绝决策见 F 盘 SMOL-FAST-TRACK-002/preview.json，命令、条件与状态见 [验收报告](SMOL-FAST-TRACK-002.md)。

## SMOL-M3S-PREP-001 · 2026-12-16

核对本地 Base 配置、微调权重、72 个 Episode 和任务元数据。两份配置使用 CAM-001 实拍全帧和正式 ROI 验证单路图像预处理。两个正式指令均可进入现有 tokenizer。VLA-M3S-V1／V2 改为端到端 SmolVLA 语言抓放及红绿四物体连续分类，优先使用无本机训练方案。[模型审核与验收路线](SMOL-M3S-PREP-001.md)
