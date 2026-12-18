# OFFICIAL-011 · 已知场景上的中英文文本抓放

在 OFFICIAL-010 的项目专用 overlay 内扩展 `roarm_task_control`。单一 MoveGroup、MTC、
既有 IKFast、FCL 筛选、FakeSystem 控制器、反馈记录器及 FK 复算沿用。文本由 Qt 的 Unicode
规范化和锚定规则解析。系统使用已知 PlanningScene 数据，无模型推理。

## 语法

| 语言 | 整条指令 |
| --- | --- |
| 中文 | `抓取 [红/蓝（可带“色”）] (圆柱体/圆柱/球体/球/物体)` |
| 中文 | `把 [红/蓝（可带“色”）] (圆柱体/圆柱/球体/球/物体) 放到目标区域` |
| English | `pick [and place] [the] [red/blue] (cylinder/sphere/ball/object)` |

执行 Unicode NFKC、大小写折叠、空白归并与句末标点剥离。中文可省略或插入空格。
`ball` 与 `球` 映射到 `sphere`。物体描述可省略颜色，`object` 或 `物体` 让形状保持通配。
唯一动作是单目标、一轮 `PICK_AND_PLACE`。空文本为 `EMPTY_COMMAND`。否定、并列、
选择、冲突条件、未知动作和未知描述均无法完整匹配，返回 `INVALID_SYNTAX`。
超长输入为 `COMMAND_TOO_LONG`。停止由独立 Trigger 服务处理。

## 目标描述与场景

管理器从经过验证的 PlanningScene 为两个物体构造 `TargetDescription`。描述含 ID、颜色、
基元形状、尺寸、带方向的世界位姿、抓取变换、放置状态和场景版本。颜色用场景 ObjectColor，
形状和尺寸用场景 SolidPrimitive，抓取变换用项目对象描述。代码逐一验证场景的对象 ID、颜色、
基元、尺寸与预期世界对象。匹配后在规划快照中再核对同一描述，MTC 由实时场景生成抓取。
匹配过滤已放置目标，按 0、1、多个候选分别返回 TARGET_NOT_FOUND、MATCHED、AMBIGUOUS_TARGET。

Scene 01 的红圆柱及蓝球分别在 Y=+50 mm、−50 mm。Scene 02 交换 Y 位置。
圆柱为半径 10 mm、高 50 mm，蓝球为半径 10 mm。首次放置的名义点 X=200 mm、Y=+200 mm，
连续第二次用 Y=−200 mm。已放置物体保留在场景及碰撞筛选中。目标上抬、释放后撤离分别
沿 world +Z 30 mm。回程保留独立 40 mm 引导段。原合法附着接触与非目标碰撞约束保留。

## 服务与状态

`TaskCommand.srv` 传入 operation、UTF-8 原文、scene_version 和 authorization。
edit 更新文本并撤销旧计划，parse 仅解析和匹配，prepare 连续完成匹配、选目标、规划和筛选。
服务立即返回操作是否受理，最终解析、匹配和准备状态通过 `/roarm_task/state` 发布。
SAFE 等待显式 start。文本 start 核对当前原文、场景版本和授权代次，随后由管理器核对控制器、
场景、关节和已筛选候选。手动模式保留选择目标与 Plan、Check、Start 的路径。
编辑、匹配请求、目标/场景变化和重新规划清除或阻止旧授权。运行期间服务端拒绝改写文本、
切换目标或场景。重置保留原有筛选回 home 与场景恢复流程。

| 状态 | Stop Task |
| --- | --- |
| PREPARING / PLANNING | 置取消标记，MTC 在迭代检查点协作抢占，当前求解调用返回后丢弃计划 |
| CHECKING | 在候选与碰撞采样检查点退出，禁止发布 SAFE |
| EXECUTING | 取消 MTC 和两个控制器，按原流程确认活动 Action 清空、反馈稳定 |
| SAFE、READY、RESETTING 等 | Stop 服务明确拒绝，SAFE 的授权可通过编辑、重新规划或 Reset 撤销 |

碰撞采样上限 2 ms，FCL 距离采样上限 10 ms，非接触样本净空须达到 2 mm。
这是离散轨迹筛选。Mock 使用规划场景的附着状态，实机夹持及 DDS 权限隔离不在本次开发验收范围。
