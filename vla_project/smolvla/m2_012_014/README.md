# M2-FAST-TRACK-012-014 · 2026-12-18

本目录保存本轮离线代码快照，按任务编号保留既有实验。执行副本与大型文件在 F 盘。没有连接设备、下发控制、改动环境、上传或训练基础 VLM。Action Adapter LOCKED，Demo V1 FROZEN，CLOUD-PAUSE-001 有效。

## 查看

工作根目录为 `/mnt/f/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs`。

- M2-012/index.html 包含数据审核、关键帧和排除原因。audit/edges.csv 为逐对判定，audit/run_plan.json 为严格窗口分段。布局 A 多出六条，完整 Episode 总数 36。
- M2-013/loss.html 为曲线，metrics.jsonl 为逐步记录，config.json 记录样本顺序与归一化。使用 M2-008 独立环境，原始基座和第 0 步动作专家核验见 base_equivalence.json。
- M2-014/index.html 为统一入口。report.html、D.json、E18.json、E.json、summary.json、video/ 为报告、评分和视频。UI 与旁边的 JS 和相对目录一起使用。打开 HTML 无需运行训练脚本。
- 三个任务各有 SHA256SUMS，包含数据集、检查点及成果，排除 M2-012/cache 下的可再生缓存。

## 数据与训练

复用 M2-011/HUMAN_ASSISTED 的 sync.jsonl、candidates.jsonl 和源图。36 份原始配置均采用 (144,4,1328,1055)，保留已经移位的 ROI。按 M2-007 原轴序，夹爪开度 π−g。只在完整连续 10 步内用实测下一状态构造 DERIVED_ACTION，未向机械臂发出目标。LeRobot v3 的每个 episode 对应一个连续片段。原始 Episode、真实时间戳和分组见各分区 source.jsonl，读取起点必须使用 window_starts.json。provenance.json 中 training_eligible=false 继续阻止通用生产训练，仅本轮明确授权使用 train 做隔离微调。D 与 E 不进入归一化。预处理缓存与 v3 全行回读对照后，训练按同一白名单和已校验的本地图像缓存读取。

F 盘 M2-012 下的 run.sh 负责离线 CPU，native.sh 负责原生几何及 FFmpeg。code/fit.py 沿用 M2-008 的模型、AdamW、余弦退火和梯度裁剪，固定种子 8013。每六步打乱六任务，任务内等概率选 Episode，再优先选运动窗口。检查点只存可训练专家、优化器、学习率调度、随机数状态，需合并 config.json 指向的原始基座。每 50 步记录六个固定 D 窗的损失，最终选点用 D 的 18 窗反归一化 MAE。验证和测试推理种子 7014。正式设备与通用训练授权未开放。

## 推理与三维

code/eval14.py 复用 LeRobot 和 model_core，code/world.py 使用 teach_mock/camera_mock.py、离线 URDF、7 个 STL 与 raster.so。桌面球框位置依据 ABC 的抓放点近似估计。D 预览与 E 布局按各自颜色排列。固定物体，无抓取吸附、物理接触或碰撞响应。视频 02–04 从真实输入重新预测，含非评分片段。视频 05 仅起点读取真实关节，模拟相机与预测关节每两步反馈，共 189 个块，种子 7014+k。后续模拟状态直接取预测，不裁剪，碰撞和限位只作诊断。sim-full.json 记录每块完整 10 步，geometry.json 记录逐步几何。

## 运行记录

预览曾因并行内存不足，改用 code/preview.py 逐张量原位重载。评估、续模拟和视频渲染进程曾以 143 退出，未确定来源。code/finish14.py 和 code/extend.py 从保留的数据恢复，完整测试按每 20 窗存进度。视频 04 重新生成，05 改为最近四秒轨迹以减少遮挡。中断发生在训练完成之后，未重复训练。历史脚本仅作快照，切勿重跑整个流水线覆盖既有结果。代码依赖相邻的 F 盘实验目录，Ubuntu 归档本身不是独立安装包。
