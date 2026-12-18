# DEMO-V1-FINAL-REFINEMENT-001 验收

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

## 检查方式

verify.py 使用面板同名服务、场景版本和执行授权令牌，保存每次 Action、
规划场景、轨迹、真值审计、J6 和关节反馈。完成状态包含 Mock 释放与 FK
校验。开发功能退出、进程关停退出和 ROS 图清理分别记录在每次运行的
exit-codes.log。

- EXP-001 使用自然语言覆盖四个颜色和形状组合。红球走 Plan Task
  与独立 Check Safety，其他三件走 Prepare Task。
- EXP-002 一轮四件分类并核对最终四槽。单独运行 Stop 测试，
  等待控制器静止和 Action 结束，拒绝旧授权，再复位。
- EXP-003 在 Scene A 抓放蓝球，在 Scene B 分别抓放圆柱和球体，
  在 Scene C 尝试红圆柱，核对规划拒绝、Start 拒绝与之后的 Reset。
- 图像测试核对七个场景的时间戳、帧 ID、标注和定位匹配。
  1920 × 1080 的 X11 取证见 evidence/display.log、
  evidence/delivery-window.log 及 evidence/after-full-control-panel.png。
- 夹爪几何对照以 Scene A 蓝球为同场景样本，两版各记录实际 J6、
  TCP 附着、STL 最近点、抬升、搬运与释放。

## 已归档的回归

| 用例 | 结果 | 记录 |
|---|---|---|
| EXP-001 红球、蓝球、红圆柱 | 抓放、约 30 mm 抬升、Home 通过 | run-7i5Jmc/task-1、task-3、task-6 |
| EXP-001 蓝圆柱 | 在 Scene 02 先搬离红圆柱后，抓放、抬升、Home 通过 | run-LhGyZS/task-3 |
| EXP-002 Stop / Reset | MTC 状态 5，MoveIt −7，250 ms 稳定反馈、无活动 Action，旧令牌被拒，Reset 成功 | run-4Si0kq |
| EXP-003 Scene A | 蓝球抓放、Home 通过 | run-4AdyIU/task-2 |
| EXP-003 Scene B | 红圆柱与蓝球均绕行注册障碍，抓放及 Home 通过 | run-4AdyIU/task-4、task-9 |
| EXP-003 Scene C | 不可行任务拒绝，Start 无授权，随后 Reset | run-4AdyIU/task-6、reset-7 |
| 图像配对与七场景 | 通过，0 个执行 Action | run-IN5YOJ |
| 相机暂停与恢复 | 双预览同步清空并恢复，成对 ROS 消息与窗口图均复核 | run-xrAooY |
| EXP-002 完整分类 | 4 完成 / 0 剩余 / 0 失败，两红两蓝分别正确入槽，Reset 成功 | run-iBFLJk、evidence/final-sorting-slots.json |

OPT-001–007 的开发结果为 DEVELOPMENT_VERIFIED，当时暂停于 PENDING_USER_ACCEPTANCE。

## OPT-008 追加验收

| 检查 | 结果 |
|---|---|
| 1920 × 1080 布局 | 左栏 599 → 300 px，中央 633 → 932 px，右栏 550 px |
| 左栏操作 | 左侧标签保留，分隔条实测可拖至 387 px，超宽内容可滚动 |
| 重启 | 默认左栏恢复到 300 px |
| 视觉冒烟 | 双图 247 × 170，源图 512 × 352，配对、过期同步清空及恢复通过 |
| 功能冒烟 | 目标匹配、计划与筛选、实验切换、旧执行授权拒绝通过，0 个执行 Action |
| 关停 | ROS 图清理通过，历史上游进程关停异常仍记录 |

OPT-008 的暂停点为 PENDING_USER_ACCEPTANCE。

## OPT-010 最终 UI 冒烟

| 核对项 | 实际结果 |
|---|---|
| 构建、启动与重启 | 通过。默认客户端 1844 × 966，左/中/右 420/822/540 px |
| 最大化 | 通过。1908 × 987 客户端，左/中/右 420/872/554 px |
| 左栏 Task Tree | name 约 308 px，层级缩进 10 px，真实运动阶段、候选解及属性视图可查看 |
| 右栏六行按钮 | 通过。双按钮各 258 px，整行 522 px，普通 31 px，Start/Stop 34 px |
| 双图 | 通过。成对源图 512 × 352，显示图各 247 × 170 |
| EXP-001、EXP-002、EXP-003 切换 | 通过。Scene B 切换验证记录在 run-T0yvXB |
| EXP-001 蓝球抓放 | 规划、查验、执行、放置及 Home 通过。放置 XY 误差 0.142399 mm |
| 控制状态 | Prepare 不执行。PLANNED 与旧授权的 Start 被拒。SAFE 后成功执行。准备阶段 Stop 进入 STOPPED，Reset 回到 READY |
| ROS 图 | 专项检查通过。上游退出异常继续单独记录 |

实际截图见 evidence/opt-010/。开发验收 DEVELOPMENT_VERIFIED。
最终暂停在 PENDING_FINAL_UI_ACCEPTANCE_AND_VIDEO_RECORDING，等待用户验收。
