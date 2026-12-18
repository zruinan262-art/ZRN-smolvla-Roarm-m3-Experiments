"""Snapshot then update current project records; retain prior records verbatim."""
from pathlib import Path
from shutil import copy2

e=Path('vla_project/outputs/VLA-DEMO-001/DAY-CLOSE-20261202')
d=Path('vla_project/demo')
state='''## DAY-CLOSE-20261202 · 当前状态

- PROJECT_STATUS = PAUSED_BY_USER
- LAST_COMPLETED_TECH_REVIEW = PHASE-02 / RECOVERY-005 / 001.5-R.15
- HISTORICAL_SPHERE_LOAD_TRANSFER = BLOCKED
- CYLINDER_DESIGN = DESIGN_UPDATED / NOT_RUN
- GPU_STATUS = GPU_PAUSED_BY_USER
- EFFORT_STATUS = PROPOSED / NOT_AUTHORIZED；Velocity 同样未授权。
- NEXT_TASK = PHASE-02 / 官方尺寸圆柱体建模及位置控制物理抓取诊断。

D01-REV-002 改用直径 20 mm、高 50 mm 的红蓝圆柱体，各一、初始各 10 g，中心距 100 mm。保留一台 RoArm-M3-S、方案 A 平面台 220×340 mm、台面 Z=190 mm、重力 9.81 m/s² 和原接触参数。Scene-001 红左蓝右，Scene-002 蓝左红右。D06-REV-001 将现行正式目标改为物体实际抬升至少 30 mm、连续 3 仿真秒无外部支撑并自然释放。每版各 5 次，至少 4 次成功（80%）。V2 未授权。

本轮仅离线收尾和只读检查。停止开发，等待用户明确恢复指令。禁止自动进入 R.16、001.2 或 PHASE-03。以下原有球体、100 mm、Effort 提议与早期状态均为历史记录。'''
design='''### 生效修订

**D01-REV-002** 覆盖旧球体抓取物定义。保留 D01-REV-001 的方案 A 平面工作台。官方依据为 waveshareteam/roarm_ws，ros2-humble，提交 40dbd84b553695212fab713e8465f817ba95454d。MTC 的 roarm_config.yaml 22–27 行给出高度 0.05 m、半径 0.01 m，pick_place_task.cpp 80–87 行定义 CYLINDER。它是规划碰撞物体，尚无此示例的 Gazebo 摩擦抓取验收证据。固定源码、Blob 校验、参数见独立收尾档案。

**D06-REV-001** 抬升门槛由 100 mm 改为物体世界 Z 实际至少 30 mm。3 仿真秒、自然释放、实际物理夹持、正确目标、无误抓或安全违规、最多一次自动重试继续适用。历史 100 mm 阈值和球体失败记录原文保留。'''
plan='''### 恢复后执行顺序 · 等待授权

1. 用项目自有配置生成官方尺寸圆柱体，先核对惯量、物体中心、无臂静止、桌面碰撞和复位。
2. 重算 TCP、IK、接近姿态、接触几何和运动净空。保持官方原始机械、夹爪与碰撞几何。
3. 复用 SeededJTC、原位置控制与原生速度/逐物理步差分门控。通过启动检查、无接触接近和双侧预夹持。
4. 先验证 10 mm 无外部支撑载荷转移，再验证世界 Z 实际抬升至少 30 mm、连续 3 仿真秒保持和自然释放。左右位置与颜色互换单独保留；开发诊断不计正式试次。
5. 仅当新物体仍存在控制或承载阻塞，才重新提交位置接触反馈或单轴 Effort 供用户选择。Effort 和 Velocity 暂未授权，不自动进入 R.16。
6. 物理任务通过后仍停在 001.2 前。视觉阶段再验证圆柱体色彩分割、轮廓、中心及姿态；禁止套用旧球心算法作为已验证项。'''
accept='''### 现行正式验收

两版各 5 次，分别至少 4 次成功（80%）。选对红/蓝圆柱体，实际物理夹持并使物体世界 Z 相对初始至少上升 30 mm，连续至少 3 仿真秒无外部支撑，开夹自然下落。无非目标误抓或安全违规。每轮至多自动重试一次，保存全部失败和成功；两场景及左右位置须覆盖。历史 100 mm 口径保留作历史。'''
daily='''## DAY-CLOSE-20261202 · 本地开发收尾

- 今日已形成 SeededJTC 接管修复与独立技术记录。RECOVERY-002 三次冷启动各 5 仿真秒、低幅 J6 轨迹及取消通过；两种方案 A 平面整机无目标稳态通过。
- RECOVERY-003 重建 30 mm 球侧推时间线，修复 24 mm 下探接触，30/24/20 mm 台面预夹持达到至少 1 仿真秒。六次首次带球起抬发生 J6 差分超限，取消确认。
- RECOVERY-004 对齐六个历史时窗并核对 wrench 坐标。两组空载通过，20 mm 球的 0.5 mm 带球尝试仍触发保护，10 mm 无支撑载荷转移 BLOCKED。
- RECOVERY-005 完成 001.5-R.15。Effort 接口和安全路线评审已归档，实施仍 PROPOSED / NOT_AUTHORIZED。
- 本次收尾通过 D01-REV-002、D06-REV-001。两种颜色沿用方案 A 与原始夹爪，改用官方 MTC 尺寸的圆柱体。最终实际抬升目标 30 mm，连续保持 3 仿真秒，自然释放。历史 100 mm 与球体记录保留。
- 本轮验证历史清单及官方引用，未生成新模型或运行仿真。项目 PAUSED_BY_USER，GPU_PAUSED_BY_USER。V2、Effort、Velocity、实机及云端均未授权。
- 准确恢复点为 PHASE-02 官方尺寸圆柱体建模及原位置控制物理诊断。先静止/碰撞和几何，后无接触接近、预夹持、10 mm、30 mm、保持、自然释放及换色复现。等待用户明确授权，保留旧编号和试验结果。'''
notes={
'README':state,
'DECISIONS':state+'\n\n'+design,
'DESIGN_DISCUSSION':state+'\n\n'+design,
'DEMO_V1_PLAN':state+'\n\n'+plan,
'DEMO_V2_PLAN':state+'\n\n'+accept+'\n\nV2 仅同步物体与验收口径，仍须独立授权。',
'ACCEPTANCE':state+'\n\n'+accept,
'USER_OPERATION':state+'\n\n恢复后演示使用红蓝圆柱体，终端和录屏展示 30 mm 实际抬升、3 仿真秒及自然下落。下方历史球体命令仅供回查，当前圆柱体入口尚未开发。用户最终亲自操作和录屏。',
'PROGRESS':state,
'NEXT_TASK':state+'\n\n'+plan,
'EXPERIMENTS':state+'\n\n本轮为档案收尾，新增球体、圆柱体、Effort、Velocity 动态试验为零。历史球体载荷结果维持 BLOCKED。',
'FILE_STRUCTURE':state+'\n\n证据位于 ../outputs/VLA-DEMO-001/DAY-CLOSE-20261202/，包含官方源文件、固定提交比对、历史逐项校验、改前快照、只读环境及 SHA256SUMS。'}
updates={d/f'{name}.md':content for name,content in notes.items()}
for folder,names in [('vla_project',('PROGRESS','NEXT_TASK','EXPERIMENTS')),('learning_records',('PROGRESS','NEXT_TASK','EXPERIMENTS','INDEX','PERMISSIONS'))]:
    for name in names:
        p=Path(folder,f'{name}.md')
        link='demo' if folder=='vla_project' else '../vla_project/demo'
        updates[p]=state+f'\n\n[现行设计]({link}/DECISIONS.md) · [恢复点]({link}/NEXT_TASK.md)'
log=Path('vla_project/daily_logs/2026-12-02.md')
updates[log]=daily
for p,new in updates.items():
    dest=e/'pre-close-snapshot'/p
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        raise FileExistsError(dest)
    copy2(p,dest)
    old=p.read_bytes()
    if p==log:
        p.write_bytes(old+b'\n\n'+new.encode()+b'\n')
    else:
        p.write_bytes(new.encode()+b'\n\n---\n\n'+old)
