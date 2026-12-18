# DEMO-V1-VISUAL-CONSISTENCY-001

2026-12-06 · Asia/Seoul  
SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

## 视觉矩阵

run-ZGpTVI 通过 EXP-001 Scene 01/02、EXP-002 Scene 01/02、EXP-003
Scene A/B/C 共七个在线场景。28 个对象记录全部具有正确 OBJ ID、颜色、
形状和独立边界框。七组 RGB、Detection、CameraInfo 对应的定位结果和
TF 使用同一图像源时间。RGB 和标注图同为 512×352。初始场景中，
视觉输出 XY 与 MoveIt 记录归一到同一 world 帧后最大差为 0.000 mm
（同一视觉建模值，不能据此推断对独立真值的误差）。对照程序也验证了
四件以外仅存在桌面及适用的静态箱体，无遮挡导致的误分类未进入该矩阵。

PNG 对、各帧时间戳、实际边界框和各物体位置保存在 run-ZGpTVI。
前版截图为 evidence/before-optimization-preview.png，展示旧版独立预览
的不同步现象。三套实验新版截图为 evidence/after-exp-001.png、
after-exp-002.png、after-exp-003.png。
动态运动样本中偶有轮廓遮挡或 TF 未及时匹配，真实诊断保留。若缺少四类
有效标注，Qt 仅在原时效窗口内维持最后一个完整配对，然后两幅图一起等待。

## Mock 功能回归

- EXP-001。run-y15lvN 的四物体场景，红圆柱英文和蓝球中文各完成
  一次抓放及回 Home。释放 XY 偏差分别为 0.154 mm、0.199 mm。
  红圆柱横向对齐误差 0.106 mm，观测到的附着变换平移变化低于
  1e-12 mm。附件 ID 与世界模型没有并存重复。
- EXP-002。run-PuRwMM 的 Scene 01 队列完成 4/4 并安全复位。
  OBJ-003、OBJ-002、OBJ-004、OBJ-001 的实际释放和最终槽位分别
  归档。run-QKSOUo 的 Scene 02 初次 Prepare 无解，有限重试后通过，
  队列完成 4/4 并安全复位。两轮队列分别耗时 194.117 s 和 143.170 s，
  最终 PlanningScene 槽位 XY 最大误差均为 1.720 mm，所有物体均无附着且不重叠。
- EXP-003。run-KzOGC2 的 Scene A 和 B 各完成一次抓放，Scene C
  没有完整 MTC 解，Start 被拒，安全复位通过。B 的同起终点关节直连
  命中箱体，实际绕行感知和独立真值各 9,494 个碰撞样本和 1,944 个
  距离样本通过。两份最小净空分别为 2.930 mm 和 2.566 mm。
- Stop 和 Reset。run-F1gEF7 的排序运动中止，MTC 状态 5、MoveIt −7。
  控制器终态后连续静止 250 ms；旧 Start 被拒，Reset 返回 Home 并
  恢复四件。run-Fm5QSC 跨三个实验切换，旧授权拒绝且 MTC goal 为 0。

## 调整、失败和保护

两路图像原先独立取最新，改为精确同帧配对。原始分类依赖同色对象的
X 排序，改为像素观测中唯一的颜色与形状组合。最初四物体布局有蓝色
轮廓互相遮挡，调整后完整矩阵通过。保留没有完整 MTC 解、屏蔽碰撞、
关节控制器未就绪及视觉过期的原运行日志。EXP-001 红圆柱恢复使用已
验证的前侧放置位置，排除其它物体与开爪路径冲突。EXP-002 两色各有球
和圆柱，槽位由颜色和固定 OBJ ID 决定。第二布局曾试用 25 mm 最短接近距离，因实际 CartesianPath 未达到该
距离而恢复原值，改由场景布置增加裕量。准备期间的有限重试保持忙碌状态，
直至有安全方案或明确失败。

原有 MoveGroup/RViz 关停异常可能让严格启动器返回 1。功能和子进程退出
分别记录，不能从启动器返回 1 推断运动是否完成。
原稳定版、扩展版及优化版均只读复核。官方跟踪文件和历史记录继续保留。

## 命令与证据

本目录运行 bash build.bash。ROARM_EXTENSION_TEST=visual bash start.bash
运行七场景图像矩阵。one、layout1、layout2、obstacle、sort-stop、
integration 对应开发功能模式。完整运行记录可查各 evidence/*.log 首行
的运行目录。构建记录包括 build-initial.log、build-retry.log、
build-pick-slot.log、build-final.log 和最终 build-delivery.log（两个包通过）。最终槽位、FK 和碰撞的原始
运行证据保存在各 run-*，校验见 SHA256SUMS 和 SHA256-VERIFY.log。


## 最终状态

DEVELOPMENT_VERIFIED。七个场景视觉矩阵、12 次完成的 Mock 抓放、
一次运动中止、两套排序布局安全复位、Scene C 安全拒绝、旧授权拒绝、
构建和文件校验均有对应证据。两套布局第二份仅改变红球的初始 Y，保留
通过可见性和抓取净空验证的其余位置。归档前后保留相同 Git 跟踪状态；
已核验原稳定版、扩展版和优化版的存档校验和。ROS 图清理结果在
evidence/final-graph.log。最终停在 PENDING_USER_ACCEPTANCE，请按
USER-GUIDE.md 亲自复验。
