# DEMO-V1-BUGFIX-002 · FAST-TRACK · 2026-12-08

SYNTHETIC_RENDERED_RGB / MOCK_KINEMATIC_EXECUTION

开发基准为 OPT-010 和未提交的 BUGFIX-001。修改前工作区差异、PNG 新模块和原始用户会话分别保存在 evidence/before.patch、evidence/before-image_transport.py 和 evidence/run-JHgyRk。

## 用户故障

- 蓝球 OBJ-002 在 move to place 出现静态障碍与 link5、已附着球体接触，MoveIt 返回 INVALID_MOTION_PLAN。另一条完整的蓝球候选测得静态障碍净空 1.953 mm，被 2 mm 审计拒绝。
- 红圆柱 OBJ-003 的 move to place 候选测得静态障碍净空 1.824 mm，另一路在 move to pick 经过红球只有 1.718 mm，均被原 2 mm 门限拒绝。
- 蓝圆柱 OBJ-004 候选在 move to pick 经过蓝球时为约 1.84 mm，独立真值在 approach object 的目标物体净空约 1.82 mm。连续五次候选拒绝见原始日志。
- 首轮 GUI 回归中，Scene A 红圆柱、Scene B 红圆柱和蓝球完成。蓝圆柱三次候选均因 0.981–0.984 mm 的蓝球旁净空被拒绝。红球三次在 approach object 只完成约 18.18% 的笛卡尔逼近路径，达不到原最短距离。首轮失败完整保留在 evidence/run-D20jm2。

## 调整

| 参数 | 修改前 | 修改后 |
| --- | --- | --- |
| Scene B 双重审计附加净空 | 2 mm | 1 mm，仅用于当前 Mock 抓放 |
| Scene B 蓝球 XY | (300, −50) mm | (300, −35) mm |
| Scene B 红球 XY | (252, 95) mm | (265, −143) mm |
| 静态障碍搜索余量 | 无 | 私有规划场景每侧增加 3 mm，原碰撞模型和渲染尺寸不变 |
| Scene B 夹爪闭合 | 采样规划 | 蓝球继续用采样规划，其余目标用带碰撞检查的关节插值 |
| Scene B 红球、蓝圆柱最短逼近 | 30 mm | 10 mm |
| EXP-003 A/B 每次操作的规划轮数 | 1 | 最多 3，重试取新的有效视觉并重新核对场景 |
| Scene B 非目标感知包络 | 5 mm | 蓝圆柱 4 mm，其余 5 mm，真值审计照旧 |
| 红圆柱 move to pick 搜索目标半径 | 10 mm | 私有规划副本 12 mm，实际仍为 10 mm |
| 碰撞采样和障碍物 | 2 ms、原橙色盒 | 沿用 |
| Scene B DROP、抬升和返回净空点 | (200,200) mm、30 mm、75 mm | 沿用 |
| Scene C、关节限值、450 ms 门限 | BUGFIX-001 | 沿用 |

Scene B 的感知审计和 Mock 真值审计继续检查静态障碍、非目标物体及关节状态。仍要求直接参考搬运路径被障碍阻挡，且实际执行候选通过完整轨迹审计。有界重规划和场景调整减少手工重复请求。轨迹速度上限沿用原控制配置。无解时记录详细阶段信息。

## 命令

从 ~/roarm_ws 执行，DEMO 指下方的正常启动目录。

    bash "$DEMO/build.bash"
    env ROARM_UI_DOMAIN_ID=130 ROARM_REGRESSION_SUFFIX=-bugfix002 bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=131 ROARM_REGRESSION_SUFFIX=-bugfix002-adjusted bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles

    env ROARM_UI_DOMAIN_ID=132 ROARM_REGRESSION_SUFFIX=-bugfix002-layout bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=133 ROARM_REGRESSION_SUFFIX=-bugfix002-clear-side bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=134 ROARM_REGRESSION_SUFFIX=-bugfix002-separated bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=135 ROARM_REGRESSION_SUFFIX=-bugfix002-opposite bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles

    env ROARM_UI_DOMAIN_ID=136 ROARM_REGRESSION_SUFFIX=-bugfix002-outer bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=137 ROARM_REGRESSION_SUFFIX=-bugfix002-verified-layout bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacles
    env ROARM_UI_DOMAIN_ID=138 ROARM_REGRESSION_SUFFIX=-bugfix002-blue-approach bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacle-blue-cylinder

    env ROARM_UI_DOMAIN_ID=139 ROARM_REGRESSION_SUFFIX=-bugfix002-red-approach bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacle-red-cylinder
    env ROARM_UI_DOMAIN_ID=140 ROARM_REGRESSION_SUFFIX=-bugfix002-blue-envelope bash "$DEMO/evidence/run-regressions.bash" bugfix-obstacle-blue-cylinder

正常启动命令：

    cd ~/roarm_ws
    bash vla_project/outputs/VLA-DEMO-001/DEMO-V1-FINAL-REFINEMENT-001/start.bash

## 最低验收结果

| 用例 | 核验会话 | 成功候选的 MTC 耗时 | Start 至完成 | 放置 XY 误差 | 失败尝试 |
| --- | --- | ---: | ---: | ---: | ---: |
| Scene A 红圆柱 | run-N4lCFZ/task-18 | 0.425 s | 16.063 s | 0.154 mm | 1 |
| Scene B 红圆柱 | run-LYlC02/task-6 | 0.558 s | 17.447 s | 0.154 mm | 2 |
| Scene B 蓝圆柱 | run-Cm92nQ/task-5 | 0.528 s | 15.794 s | 0.246 mm | 1 |
| Scene B 红球 | run-N4lCFZ/task-8 | 0.415 s | 17.103 s | 0.028 mm | 0 |
| Scene B 蓝球 | run-N4lCFZ/task-14 | 0.359 s | 16.006 s | 0.213 mm | 0 |

四件均从复位后独立抓取，完成抬升、搬运、放置及 Home 返回。四条通过候选的感知和真值
审计均记录 DIRECT_REFERENCE_OBSTACLE BLOCKED，实际候选审计通过。四件各自完成后再
Reset。A 的一次失败、B 的三次失败均在同一次 Prepare 内恢复。Scene C 拒绝 Start，
随后从 ERROR 复位。另一次 Scene B 执行中的 Stop 通过取消、250 ms 静止和无活动
Action 检查，随后 Reset 回到 READY。EXP-001/002 分别完成切换、视觉有效性和抓放/
分类指令解析冒烟。OPT-010 的 RViz 配置、启动参数和控件源码沿用 BUGFIX-001。

最终证据跨同一布局的三个会话。run-N4lCFZ 保留两个圆柱补验前的失败和其余已通过项，
因此该脚本退出为 1。两个随后按物体限定的补验均功能退出为 0。历史调整与最终补验
合计记录 58 次非预期规划或审计失败、1 次场景视觉预检失败，Scene C 的 7 次预期拒绝
另计。两场球体及 Scene A/B/C 的运行证据与所有中间试验同样保留。

MoveGroup / RViz 仍有历史关停异常，各已验收会话关闭后的 ROS 图为空。
本次为最低功能验收，尚无大规模统计能证明每次首轮必过。

DEMO-V1-BUGFIX-002
PENDING_USER_ACCEPTANCE_AND_VIDEO_RECORDING
