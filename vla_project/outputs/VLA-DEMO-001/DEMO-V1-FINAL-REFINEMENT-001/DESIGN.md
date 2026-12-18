# DEMO-V1-FINAL-REFINEMENT-001

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

基于 DEMO-V1-VISUAL-CONSISTENCY-001 与 Git 06689f28423ed539ada7253e9e6be31a0c41d6c7。交付目录使用独立 ROS overlay。

## 控制面板

Target Object 控件及其 RViz 客户端移除。Task Command 解析颜色和形状，原有 manager
匹配场景对象 ID、锁定场景版本和抓取描述、校验计划与授权。状态继续发布 Selected Target。
自动分类沿用队列、候选槽位和每次抓取前的视觉、安全检查。保留 manager 的后台选择服务。

图像标签并排固定为 252 × 170 Qt 像素，基准缩放框为 126 × 85。512 × 352
源图按比例缩放到约 247 × 170。双图按时间戳、帧 ID 和尺寸配对，切换、重置或
帧龄超过 450 ms 时同步清除，相关代码沿用基准。

## 球体标定

参考 DEMO-V1-OPTIMIZATION-001 的 evidence/mesh-calibration.py、
mesh-opening-sweep.txt、grasp-comparison.json 和 REPORT.md。
本次用当前 URDF 的 origin、axis、limit、STL 文件比例与实际轨迹 CDR 复算。
link5 是固定指，gripper_link 是活动指。hand_tcp 固定于 link5，平移为
(0, 0, 115.428) mm，RPY 为 (1.5708, −1.5708, 0) rad。
J6 绕活动关节局部 +Z 旋转，零点为 SRDF close，1.5 rad 为 open。
扫角中同一截面的活动指内表面沿 link5 +X 离开固定指。
两夹爪的 visual 与 collision 分别使用相同文件、原点与比例。

原球体走 GenerateGraspPose / ComputeIK，5D IK 的工具角变化后会影响实际
TCP 局部偏移。实测原版 Scene A 蓝球球心 TCP Y 约 −11.39 mm。
零位闭合又使活动指几何穿入球面。两处共同影响抓取姿态。第一轮 0.513 rad 与 −0.25 mm 的试案在逼近阶段固定指净空不足，原有 2 mm 独立门限拒绝执行。

保留原球体深度和高度，采用 hand_tcp (−30, −2.65, −15) mm、J6 0.584 rad。
让 GraspCenter 用实际 5D FK 迭代补偿，场景中的球体坐标来自视觉。
标定点位于 link5 约 (2.65, 15, 85.428) mm。最近点用三角形投影和三边计算。
J6 闭合角按球体实际的倾斜活动指接触点确定。球心截面开口与三维最近点
之间的距离分别记录，因为两指的三维最近点处于不同深度。
Attach Object 沿用 MoveIt 的 hand_tcp 相对变换，后续以同一相对变换生成放置
和抬升轨迹。球体 10 mm 半径、圆柱 0.60 rad 与 −2.8 mm 对齐及外红槽
0.55 mm 余量沿用项目配置。原有碰撞和执行授权门限沿用基准。

几何脚本、源网格哈希、关节扫角、实际测量和正侧面投影在 evidence/。
测量适用于 Mock 几何，实物夹持力、摩擦和动力学在本任务范围之外。

EXP-002 红球外槽 X 由 200 调整到 206 mm，Y 仍为 214 mm。较早候选开爪时
对已放置红圆柱的感知净空为 1.860 mm，原有 2 mm 门限阻止执行。
新的位置仍在同一红色分类区域。槽标记、放置输入和验证共同使用 slotX、slotY。初选 Y=220 mm 时离线检测将红球判为 UNKNOWN，因此改沿 X 方向移 6 mm。

## OPT-010 · FINAL-UI-LAYOUT

保留 Qt/RViz 原生窗口与可拖动 Dock。stability001.rviz 设置左栏
420 px、右栏 540 px。独立 overlay 在原生 MTC 视图上调整 Qt 属性，
将候选解视图置于任务树下方，缩小树层级缩进并让 name 列填充剩余
空间。悬停提示读取当前模型单元格的真实名称。原任务模型、属性、
候选解、数值及操作保留。

右栏从 Experiment、Scene 顺序进入双图、命令、六行按钮和可滚动
状态区。按钮由原 Qt 样式、标准媒体/列表/刷新图标和内绘的定位、
消息、盾牌图标组成。Prepare 浅绿是操作提示，执行授权仍由
Safety Status 与启用状态定义。状态区先显示实时字段与真实 XYZ，
后续日志通过原滚动区查看。图像渲染和同帧规则沿用基准。
