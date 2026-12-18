# DEMO-V1-FINAL-REFINEMENT-001 · FAST-TRACK

2026-12-07 · Asia/Seoul

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

## 球体异常与修复

在 EXP-003 Scene A 对照原版和交付版的同一蓝球。基准球体使用原生
GenerateGraspPose / ComputeIK 的单次目标位姿，5D IK 解出的实际工具角使附着
偏离目标 TCP 局部位置。J6 又闭合到 URDF/SRDF 的零位，活动指穿入直径 20 mm
球面。新抓取用实际 FK 迭代对齐，球体配置为 TCP (−30, −2.65, −15) mm、
J6 0.584 rad。圆柱继续用其原有参数，相关场景的独立碰撞及授权门限沿用
基准。首轮球体参数和途中低净空规划拒绝证据已保存。

两指 STL 的 visual/collision 配置一致，比例 0.001。球体中心高度落在
link5 的 Y 约 15 mm，球心位于 link5 Z 约 85.4 mm。J6 局部 +Z 旋转
范围 0–1.5 rad，扫角见 sphere-geometry.json。

| Scene A 蓝球量测 | 原版 | 交付版 |
|---|---:|---:|
| TCP Y 球心坐标 mm | −11.393 | −2.755 |
| 球心到有效截面中心的横向偏差 mm | 19.398 | 0.318 |
| 球心到标定纵向深度的偏差 mm | 2.244 | 0.005 |
| 反馈 J6 闭合 rad | 0.000009 | 0.584008 |
| 球心截面有效开口 mm | 4.043 | 24.927 |
| 两指最近接触点间距 mm | 21.539 | 21.957 |
| 固定指球面净空 mm | +11.419 | +2.781 |
| 活动指球面净空 mm | −6.936 | +0.133 |
| 抬升 mm | 30.010 | 30.010 |
| 放置 XY 误差 mm | 0.223 | 0.222 |
| MTC 规划 s | 1.336 | 0.423 |
| 执行 / Home | 成功 / 是 | 成功 / 是 |

有效开口是沿 link5 X 穿过球心的两指内截面间距。三维最近点处在不同纵向
深度，净空按最近三角面距离减去 10 mm 球半径。圆柱与球体完整 FK/附着和
安全审计见 evidence/。两版 Scene A 各采集 3 组完整附着场景，附着相对
平移的最大变化均小于 10⁻¹¹ mm，旋转矩阵元素最大变化小于 10⁻¹⁵，
没有目标 ID 同时出现在附着和世界列表。释放位置与下放完成时的关节 FK
在数据精度内一致。正侧图为按真实附着 FK 得出的 STL 投影。
before-blue-sphere-lift.png 与 after-blue-sphere-lift.png 为实际 RViz 截图。
抽取的五组交付版球体附件中，最大横向偏差为 0.342 mm。每组闭合按
101 个 J6 样点求活动指球面净空，最小值为 +0.113 mm。

## 界面

1920 × 1080 X11 的 RViz 客户区实测为 1844 × 966。右侧 550 px 控件栏
显示 Experiment、Scene、Task Command、全部任务按钮和 Selected Target。
Target Object 选择框移除。Plan Task 和 Prepare Task 均从 Task Command
匹配 ID，Plan Task 保留独立 Check Safety。两图以 252 × 170 显示区域
并排，实际画面为 247 × 170，来自 512 × 352 源图。七场景采集保留了
同时间戳、帧 ID、场景切换水位与帧龄检查。证据为
evidence/after-full-control-panel.png、evidence/after-paired-previews.png
和 run-IN5YOJ 的配对图像及 JSON。

在空闲时暂停本机 Mock 相机，RViz 两预览同时显示 Waiting for paired frame。
恢复相机后，ROS 端再次收到同时间戳的 512 × 352 RGB、检测图和定位，
RViz 截图复核双图同步恢复。最终画面见 run-xrAooY 与 evidence/previews-*-verified.png。

## EXP-001 与 EXP-003 功能结果

在 EXP-001 Scene 01，红球、蓝球、红圆柱分别在 run-7i5Jmc/task-1、
task-3、task-6 完成。蓝圆柱在 Scene 02 通过正常任务搬离旁边红圆柱后执行，
记录为 run-LhGyZS/task-3。四件均通过控制器反馈、放置复核及 Home 检查。
未搬离相邻物体时，蓝圆柱在 Scene 01 和 Scene 02 的安全拒绝保留在证据中。
按本轮范围保留两个圆柱的拾取偏移与闭合角。

| EXP-001 | 场景 | 抬升 mm | 放置 XY 误差 mm | 独立审计净空 mm |
|---|---:|---:|---:|---:|
| Red Sphere | 01 | 30.011 | 0.060 | 2.769 |
| Blue Sphere | 01 | 30.010 | 0.142 | 2.744 |
| Red Cylinder | 01 | 30.010 | 0.154 | 2.633 |
| Blue Cylinder | 02 | 30.009 | 0.062 | 2.052 |

EXP-003 为 run-4AdyIU。Scene A 蓝球成功。Scene B 红圆柱和蓝球的直连参考
在感知与独立真值两套校验中均与注册障碍相交，实际替代轨迹通过碰撞检查。
独立审计的最小净空分别为 2.633、2.744 mm。Scene C 红圆柱没有完整解，
Start 令牌服务拒绝，随后碰撞检查下 Reset。场景、路径和 Action 按序归档。

Scene B 红圆柱的实际 TCP Y 为 −2.906 mm，J6 为 0.600008 rad。
同期红圆柱的 TCP 对齐与历史 DEMO-V1-OPTIMIZATION-001 的 −2.906 mm 一致。
蓝圆柱使用原有独立的圆柱标定，运行结果可查 evidence/exp-001-transforms.json。

## EXP-002 自动分类

run-iBFLJk 完成 Scene 01 四物体，完成 4，剩余 0，失败 0，138.239 s。最终四槽 XY 最大误差为 1.720 mm。
四槽世界场景与最后一帧定位独立复核均通过。红球释放点由 X 200 移至
206 mm，Y 214 mm 保留在原红区。原位红球开爪相对已归位红圆柱的感知净空
为 1.860 mm，落点沿 X 调整后红球候选的感知最小净空为 2.223 mm，
独立真值最小净空为 2.766 mm。蓝圆柱执行前视觉时效检查触发一次系统重采、
复审，随后成功。队列和四槽详情见 evidence/exp-002-runtime.json 与
evidence/final-sorting-slots.json。

run-4Si0kq 验证 Stop、MTC 取消、250 ms 静止、无活动 Action、拒绝旧授权
和显式 Reset。该运行在红球外槽调整之前完成，涉及的首目标红圆柱、停止和
复位逻辑沿用同一实现。

## 版本保护与暂停点

Git 仍为 ros2-humble 的 06689f28423ed539ada7253e9e6be31a0c41d6c7，
跟踪文件状态与基准一致。交付位于被项目忽略的独立 outputs 目录，未提交或推送。
基准与历史优化版 4,681 条 SHA256 记录复核通过。
没有启动云端 GPU、下载模型、训练、实机或 Gazebo 接触实验。

功能验收及 ROS 图退出检查通过。RViz 与 MoveGroup 关停期间保留上游非零退出
记录，start.bash 的进程清理结果允许显示 1。原版回放亦观察到此问题。
个别启动尝试的 hand_controller 或固定 TF 尚未就绪，均保留安全拒绝证据。
正式经验证的用例见 ACCEPTANCE.md。

本版 SHA256 覆盖源代码、运行脚本、档案校验清单和已归档证据。
工作区生成的 workspace/build、workspace/install、workspace/log 由 build.bash 复现。

OPT-001–007 的开发状态为 DEVELOPMENT_VERIFIED，当时暂停于 PENDING_USER_ACCEPTANCE。
最后一轮分类在四槽核对后已 Reset，开发测试会话结束。下一步仅由用户按
USER-GUIDE.md 启动本版本并完成人工验收。

## OPT-008 · 左侧面板与配置持久化

在 1920 × 1080 X11 桌面测量同一 1844 × 966 RViz 客户区。左栏
从 599 px 降为 300 px，缩减 49.92%。中央场景视口从 633 px
增至 932 px，增加 299 px（47.24%）。右侧控制栏始终为 550 px。
两张预览仍各为 247 × 170，源图保持 512 × 352。前后完整截图为
evidence/opt-008/before.png 和 evidence/opt-008/after.png。

默认布局保存于 stability001.rviz。仅修改序列化左栏宽度与显式
Left Dock Width。为受 Qt 最小宽度约束的左栏控件提供滚动视口，
保留原控件、标签与分隔条。重启恢复 300 px，拖动实测可到 387 px。
模型、工作台、场景、标记和轨迹显示设置保留。

专项测试覆盖新进程启动、双图同步清空及恢复、自然语言准备与安全筛选、
实验切换和旧令牌拒绝。本轮冒烟发送 0 个执行 Action。ROS 图正常退出。
历史 RViz/MoveGroup 关停非零退出仍有记录。原功能矩阵沿用上轮证据。

初始 4,125 项逐项通过。变更前的配置、代码、文档、清单和验校输出
保存在 evidence/opt-008/history/。旧清单按原字节再验证，变更文件
通过原件快照验证，其他旧路径直接检验。新清单与旧清单并存。
本地提交范围为本版源代码、启动构建入口、配置及本轮专属档案。
完整运行证据、汇总档案与生成文件保留在本地。

## OPT-010 · FINAL-UI-LAYOUT

以 1920 × 1080 X11 实测。默认 1844 × 966 客户端的左、中、右
分别为 420、822、540 px，占去掉分隔条后宽度的 23.57%、46.13%、
30.30%。最大化后 1908 × 987 客户端的三个区域为 420、872、554 px，
占 22.75%、47.24%、30.01%。重启时配置恢复默认布局。

Task Tree 的 name 实测约 308 px，保留数值、真实任务层级、候选解与
Properties。截图中的阶段包括 move to pick、approach object、
close hand、attach object、lift object、move to place、
lower object、open hand、detach object、retreat after place 和 move home。
长名的悬停提示从原模型读取。官方 MTC 插件源代码保持原样。

右侧按照指定六行排列，双按钮 258 px，整行 522 px。常规按钮 31 px，
Start/Stop 34 px，行间 6 px，文字 13 px，图标 16 px。状态区域 289 px，
较 OPT-008 增加 28 px。双图成对显示各 247 × 170，源图 512 × 352。

run-T0yvXB 完成三个实验切换和一次 EXP-001 蓝球抓放，约 30 mm 抬升，
执行与 Home 返回成功。Prepare、分步 Plan 与 Check Safety、Start、
Stop 和 Reset 均已核对。准备阶段 Stop 取消时未发送抓放 Action，
PLANNED 和旧授权的执行请求均被拒。后续 Reset 返回 READY。
常规重启与最大化见 run-XyHiFs。功能验证和 ROS 图清理通过。
原上游关停异常仍记录于 process-exits.tsv。原完整回归矩阵沿用，
本轮为专项布局与功能冒烟。

界面证据位于 evidence/opt-010/，包括前后全图、任务树、右栏及四状态。
旧 4,420 项清单与原始快照保留并逐项复核。新清单另行逐项通过。
开发状态 DEVELOPMENT_VERIFIED。
暂停点 PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING。
下一步是用户检查最终界面并正式录制三个 Mock 实验。
