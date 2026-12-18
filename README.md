# ZRN-smolvla-Roarm m3-Experiments

RoArm-M3-S 与 SmolVLA 多任务抓放实验，包含 ROS 2 Humble、MoveIt 2、中文示教台、LeRobot 数据处理、动作专家微调、离线推理和 Bullet 仿真。

## 查看实验

下载并解压仓库，使用桌面浏览器打开 [experiments/M2-016/index.html](experiments/M2-016/index.html)。保留文件夹结构即可本地查看。页面可选择六条指令、切换检查点、旋转视角、拖动时间轴和对照真实关节观测与模型预测。公开版仅提供模拟画面，实拍图片未发布。查看页面无需连接设备。

- [第二轮验收报告](experiments/M2-016/reports/report.md) · [全部动力学尝试](experiments/M2-016/simulation/challenge/progress.json) · [分任务误差](experiments/M2-016/reports/evaluation.json)
- [数据诊断](experiments/M2-015/README.md) · [逐示教阶段统计](experiments/M2-016/reports/phases.csv) · [两轮训练曲线](experiments/M2-016/loss.html)

## 结果与限制

36 条人工辅助示教，5 Hz，使用下一时刻绝对关节位置作为派生标签。第二轮在本地 CPU 上新增 1,200 步训练，D 验证集选出 Step 800。E 布局已用于历史分析，不能视为新的独立测试。

| E 布局共同 352 窗口，前 5 步 | MAE |
| --- | ---: |
| 保持当前姿态 | 0.932° |
| 原始 SmolVLA | 9.972° |
| 第一轮 Step 1000 | 2.726° |
| 第二轮 Step 800 | 2.224° |

六任务动力学抓放成功 **0/21**。有 3 次目标触指，均未稳定夹持。另有一次运动学对照。球体位置、接触参数和模拟相机均为估计。该模型未通过实机自主抓取验收。

## 目录

| 路径 | 内容 |
| --- | --- |
| [src](src) · [ROS 2 说明](ROS2_ROARM.md) | 基于 [Waveshare roarm_ws](https://github.com/waveshareteam/roarm_ws) 的工作区及上游说明 |
| [vla_project](vla_project) | 系统设计、配置、脚本、测试与开发档案 |
| [Demo V1](vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001) | 历史仿真与演示源码 |
| [m3s](vla_project/m3s) | 相机、设备接入、标定与实验记录 |
| [smolvla](vla_project/smolvla) | 示教台、同步采集、训练和推理工具 |
| [第一轮](vla_project/smolvla/m2_012_014) · [第二轮](vla_project/smolvla/m2_016) | 实验代码快照 |
| [experiments](experiments) | 阶段报告、数据处理脚本、统计、预测对照和仿真记录 |

## 公开范围

本仓库是独立的公开快照，保留原实验编号及失败结果。未包含个人文件、凭据、原始相机素材、完整示教数据集、模型权重、虚拟环境、编译缓存与历史 Git 对象。实验文档中的本地绝对路径、私有设备地址和标识已经部分替换，部分引用指向未发布的本地资源。数值轨迹含人工辅助观测和 DERIVED_ACTION，不能当作真实控制命令。完整训练复现需要自行准备本地依赖、数据和模型。

硬件代码仅供工程参考。历史脚本中包含真实设备和训练入口，请先阅读 [安全说明](vla_project/SAFETY.md) 并检查配置。上游代码和资源保留各自的版权与许可声明。
