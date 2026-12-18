# SMOL-005-RECOVERY-003 · 路线 C

恢复自 SMOL-005-RECOVERY-002。路线 A 的 Pro 专属描述与标定、路线 B 的跨型号映射保留原证据。路线 C 使用原始双相机数据和通用 M3 FK，控制命令 0。

## RECOVERY-003.1–003.3 · 视频及相机可辨识性

从固定数据集导出 56 组双相机观测（112 张原始 RGB PNG）。拟合候选 Episode 0、12、33 共 27 组，独立验证 Episode 21、46、71 共 29 组。索引保存 Episode、帧、State、Action、任务及数据表／双路视频 PTS。视频 PTS 与对应表中时间戳最大差 0.763 µs。训练原视频为 640×480、20 Hz。分样按初末帧、时间分位、肩／肘／腕步间变化最大点及 J6 数值极值选择；时段与数值仅作为候选语义标签。

目视查看 Episode 21 的双视角序列。88 帧夹爪靠近糖果，160 与 176 帧可见抓取接触及持物，264 帧到达盒口，301 帧盒内已可见物体，352 帧回到接近初始构图。夹爪可见分开和收拢外观，开度未测量。上述为目视事件描述，图中黄色边框来自 OpenCV 低可信候选。

对每个视角独立作阈值分割、形态学闭运算及连通域分析。Front 的固定底座部分从上边缘截断，运动时暗色组件可和连杆混合。Wrist 显示近端夹爪，边框、包裹物和背景混杂。两路均是 56/56 个最大组件触到搜索区边缘；未接纳任何肩、肘、腕、TCP 或夹指物理关键点。Front 可作固定透视的候选，Wrist 随末端移动的画面可见，真实安装矩阵、畸变及内外参未提供。

合成图使用此前独立简化场景，Front 焦距 555 px、Wrist 370 px；候选 FK 图使用任意观察位姿、焦距 650 px。参数均为虚拟可视化设置。已知的是通用 M3 Xacro 的六个位置关节骨架，并在诊断中以 FK 计算世界坐标；录像 Pro 的对应结构尺寸无独立测量。

## RECOVERY-003.4–003.5 · 拟合与留出验证

固定底座点对六个可动关节的 Jacobian 秩为 0。使用合成点验证未锚定相机偏航和底座偏航的规范自由度，联合改变后投影最大差 3.553e-15 px，该差值是数学构造精度。实际 J3 处缺少可信可动点或已测相机，J3 正负方向和零位、其余关节偏移及真实内外参保持 NOT_VERIFIED。物理标定非唯一，关节关键点重投影误差为 NOT_VERIFIED。

唯一使用真实图像拟合的数值代理是 Wrist 暗色组件像素宽度对原始 J6 值作线性最小二乘。拟合 27 帧 RMSE 21.97 px，留出 29 帧 RMSE 24.18 px，留出以训练均值为常量的基线 RMSE 39.68 px。留出各 Episode RMSE 为 29.77、18.99、22.01 px；训练分组留一 Episode 的斜率在 51.46–120.15 px/原始数值单位间变化。轮廓具有统计信号但有截断、物体干扰和透视混合，不能据此确定物理开闭阈值、方向或毫米开度。

另将三个留出 Episode 的真实画面与通用 URDF 的 raw-as-radians FK 骨架并排，任意相机只帮助查看姿态假设。无标定模型接纳，因此没有新的全量物理映射越限值。沿用上一轮对 72 Episode、27,418 帧的静态候选统计：恒等弧度 State/Action 越限 8,789/16,000；J3 额外减 π/2 为 8,657/15,860；J6 使用 π−q 直接进入通用 URDF 为 27,418/27,418。没有以越限率拟合，也没有改动或裁剪 URDF 限位。

## RECOVERY-003.6 · 非执行运行时审核

独立审核器用单调时钟检查新鲜度和期限，用代次拒绝 Reset 前观测，审查位置、速度和步幅。完整合成关节路径及持续时间经 stdin 送入独立 MoveIt/FCL 进程，逐段按 0.002 rad 检查，再于结果返回后复查时钟。两类已知场景为通用 M3 桌面和固定障碍物。12 个集成测试通过，包含 25 段提交路径的中途世界碰撞（第 208 个采样检查、段索引 9）、折叠自碰撞、有效姿态仍锁定、越限、超速、步幅、过期、推理超时、审核期间过期、Stop、Reset、未知场景。既有 13 项单元／回归测试通过。入口初次由于 shell 续行误形成额外 xacro 参数失败，改用显式变量和单次命令后通过。

审核场景仍为固定预置，未验证实际控制器插值、夹指连续扫掠、在线场景更新或中途取消 CPU 推理。FCL 离散路径检查通过后仍保留连续净空未证实及映射锁定。任何审核结果均无控制器输出。

## RECOVERY-003.7 · 备选公开资源

Hub API 搜索 roarm_m3、roarm-m3 与 RoArm-M3-S，合并审查 28 个数据集与 3 个模型。只读取卡片、配置、元数据和文件名。30 张卡可读、1 张返回 404；未找到同时明确 M3-S 型号和公开匹配 SmolVLA 权重的资源。

| 候选 | 实际证据 | 兼容性限制 |
|---|---|---|
| [dudulrx0601/roarm_m3_test_0225](https://huggingface.co/datasets/dudulrx0601/roarm_m3_test_0225) | 50 Episode、8,700 帧、6D State/Action、laptop/phone 两路 | 元数据只写 roarm_m3。具体型号、采集驱动提交、标定和 SmolVLA 权重未验证 |
| [dudulrx0601/roarm_m3_test](https://huggingface.co/datasets/dudulrx0601/roarm_m3_test) | 50 Episode、4,739 帧、6D、两路相机 | robot_type 为 unknown。THULab 转存不补足标定 |
| [anzelesnik/roarm_m3_pickcolor_sim](https://huggingface.co/datasets/anzelesnik/roarm_m3_pickcolor_sim) | 58 Episode、48,780 帧、6D、agentview/eye-in-hand 两路 | RoArmM3 仿真，M3-S 专属几何、标定和配套 SmolVLA 权重未验证 |
| [polrolnik2/smolvla_roarm_m3_candy_pick_place](https://huggingface.co/polrolnik2/smolvla_roarm_m3_candy_pick_place) | 已导入，配套 GHOST Pro 数据集 | Pro 到 S 的部署证据依然缺失。另两项公开模型为 π0.5 |
| [Tiny-STM](https://link.springer.com/article/10.1007/s44564-026-00023-0) | 文献明确使用 M3-S，报告 30 条示范和三维末端位移输出 | 按请求提供数据与代码，未找到公开 LeRobot 数据和匹配 SmolVLA |

## RECOVERY-003.8 · 验收与停止

证据在 F 盘 SmolVLA/outputs/SMOL-005-RECOVERY-003，124 个文件以 manifests/SMOL-005-RECOVERY-003.sha256 校验。索引 keyframes.json；视觉验证 visual-calibration.json；姿态对照 holdout-fk-hypotheses.png；相机对照 real-generic-comparison.png；运行时诊断 runtime-safety.json；候选资源 public-resource-audit.json。源码位于独立 SmolVLA scripts 和 collision_audit。运行 run-recovery003.sh 的 vision、analyze、resources、safety、seal、verify 子命令分别对应各产物和校验。

路线 A、B、C 的动作执行统一暂停于 **SMOL-005-RECOVERY-003 / RECOVERY-003.8 / BLOCKED_EXTERNAL_CALIBRATION_EVIDENCE / ZERO_COMMANDS**。优先等待来源可追溯的轴向、零位与夹爪标定，或带尺度基准与清晰同步运动点的参考数据。当前视频支持视觉筛查，可以继续作为已归档诊断材料。停止自动映射恢复，不创建重复任务或启动 SMOL-009。Demo V1 冻结源码、原 π0 环境、CLOSE-002 与 CLOUD-PAUSE-001 保持有效。本轮未训练、实机操作、租 GPU 或执行 Git 写入。
