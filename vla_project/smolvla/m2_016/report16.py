from audit import *
import statistics as st
B=Path('../M2-015');D=Path('reports');S=Path('simulation')
j=read(S/'challenge/progress.json');sel=read('selection.json');end=read('finished.json')
s=sel['best'];score=read(D/'evaluation.json');lang=read(D/'language.json')
first,second=map(lambda f:read(S/(f+'-stats.json')),['first','reference01'])
tr=lines('logs/metrics.jsonl');sample=read(D/'actual_sampling.json')
assert [r['step'] for r in tr]==list(range(1,1201)) and all(r['max_delta']>0 and r['grad_norm']>0 for r in tr)
wins=sum(x['success'] for x in j['all']);N=len(j['all'])
t=[x for x in sel['history'] if x['step']==s][0]
allmae=lambda k:score[k]['全部']['all']['mae']
L=[];add=L.append
add(f"""# M2-016-GOAL-001 · 抓放实验验收

共完成 {N} 次动力学尝试，严格成功 {wins} 次，成功率 {wins/N:.1%}。另有一次红球左框运动学对照，单独列出。所有输入和结果均来自本地离线实验。未连接设备。

## 窗口恢复与 ROI

M2-011.1 为容纳初姿底座，将 1920×1080 原图的裁剪框从 (560,4,1328,1055) 向左移 416 像素。36 条示教元数据、任务配置与采集模块一致。旧框仅留在历史预检和对照图。ABC、D、E 均单次裁剪、RGB、不旋转、不翻转，等比缩至 256×203 后补黑边再进入 512 方图。首帧三球两框均可见，接近时手和夹爪会遮挡球。实拍与仿真无法像素对齐，模拟取 320 方图中间 256 行，缩成 256×204。运动学沿用旧镜头，动力学按 ABC 粗调视场，仍缺少真实人手、反光和防滚皮筋。详见 ../M2-015/ROI.png 及 index.html。

保留 ABC 24 条、D 6 条、历史 E 6 条。HUMAN_ASSISTED，DERIVED_ACTION 为 q(t+1)，J6 为 π−g。按原始连续段隔离缺失、时间异常、越限及跳变，未插值、未裁剪动作。三分区 LeRobot v3 独立回读分别 1977、699、577 个完整窗口。沿用第一轮 ABC 归一化参数，保留新 ABC 统计以供检查。F 未参与。

方案 | 训练窗口 | 不同监督边 | 接近段边 | 闭合段边 | 张开段边 | 明显张开边 | 主释放事件覆盖 | D 明显张开边
---|---:|---:|---:|---:|---:|---:|---:|---:""")
ph=read(B/'phases.json')
for k in ('10','8','5','尾10'):
 a=[x for x in ph.values() if x['split']=='train'];v=[x['stats'][k] for x in a]
 seq=[k,sum(x['count'] for x in v),sum(x['unique'] for x in v),*[sum(x['covered'][i] for x in v) for i in (0,1,5)],sum(x['opening'] for x in v),str(sum(bool(z['event'][1]) and x['clear'][1] for x,z in zip(a,v)))+'/24',sum(x['stats'][k]['opening'] for x in ph.values() if x['split']=='validation')]
 add(' | '.join(map(str,seq)))
add(f"""
5 步多 632 个窗口、365 条独立监督边，释放段增加 16 条边。旧统计 3/24 按峰值之后的起点算，含微小变化。按进入峰值的明显张开边复核，十步 2/24，五步 3/24（12.5%）。16 条跳变、4 条相机间隔异常，重叠 2 条。其余有 3 条开度变化不明确、1 条仅余 9 步连续段。缩短窗口不能修复 18 条异常主边。阶段为关节与位置估计，非接触真值。逐条见 phases.csv。LeRobot 掩码已通过三步有效、两步屏蔽的损失均值检查，合法自然尾补齐没有新增窗口。训练仅使用完整块。

## 动态训练与选模

从第一轮 Step 1000 权重开始，H5、5 Hz、CPU、Batch 1、种子 8016、AdamW 余弦学习率 6e−6 起。冻结视觉语言模型，仅更新动作专家。应预算调整在 500 步保存后中断，恢复优化器、调度器及随机状态，从 501 连续更新到 {len(tr)}，未重做此前更新。新增训练用时含评估 {end['elapsed']/60:.2f} 分钟，平均优化 {st.mean(r['seconds'] for r in tr):.3f} 秒/步。首尾 100 步平均损失 {st.mean(r['loss'] for r in tr[:100]):.4f} → {st.mean(r['loss'] for r in tr[-100:]):.4f}。六任务各 200 次，每条示教 50 次。覆盖不同窗口 {sample['unique']} 个，单窗最多 {sample['repeat_max']} 次，全静止 {sample['still']} 次，明显开合 {sample['clear']} 次。具体分布见 actual_sampling.json。

D 固定 18 窗，整体、运动、J6、抓取、闭合、搬运、释放分别占 10%、10%、25%、15%、10%、10%、20%。自 600 步起每 200 步检查，连续两次相对历史最佳改善不足 2% 停止。最佳 {s}，重载动作专家后首个固定窗口最大差 {read('manifests/reload.json')['max_delta']} rad。动态评分以 selection.json 为准，保存时的原评分仅留档。

步 | 综合 | MAE | 运动 | J6 | 抓取 | 闭合 | 搬运 | 释放 | 验证损失
---|---:|---:|---:|---:|---:|---:|---:|---:|---:""")
for v in sel['history']:add(str(v['step'])+' | '+' | '.join(f'{v[k]:.4f}' for k in ['score','mae','moving','j6','grasp','closing','carry','release','val_loss']))
add("""
## E 历史复评

第一轮完整十步 3.47°、保持 1.69°只作历史参照。以下用相同 352 个真实窗口，固定噪声 7014，比较共同前五步。速度外推在段首无前帧时使用零速。动作变化大于 0.25° 为运动。统计有重叠，不能当作独立试验。开合事件按对应阶段单步变化 ≥3° 检测，单位为命中窗口数/含事件窗口数。若无分母则无证据。详细各任务、各关节、平滑度、越限比例和原始块推理耗时见 evaluation.json。

方案 | MAE | RMSE | 运动 | J3 | J4 | J6 | 闭合 | 释放
---|---:|---:|---:|---:|---:|---:|---:|---:""")
for k,name in zip(['hold','velocity','base','first','best','final'],['保持','恒速','原始','第一轮','第二轮最佳','第二轮末次']):
 v=score[k]['全部'];m=v['all']
 add(name+' | '+' | '.join(f'{x:.3f}' for x in [m['mae'],m['rmse'],v['moving']['mae'],*[m['axis'][i] for i in (2,3,5)]])+' | '+' | '.join(str(v[u]['hits'])+'/'+str(v[u]['windows']) for u in ('close','release')))
add(f"""
## 语言和视觉

六条英文指令分别绑定，独立回读、六组 token、前向和原有特征指纹检查未检出复用错误。冻结的 VLM 可通过注意力为动作专家提供条件。相同真实图像和状态分别换六条指令、使用 7014～7016 三个种子。评估 TCP 末步侧向次序，E 的 +Y 至 −Y 为绿、红、蓝，左框在右框的 +Y 一侧。波动为共同五步三轴标准差平均值，毫米。方向次序仅为必要参考，不能证明抓取正确。""")
for k in ['first','best']:
 for phase,v in lang[k].items():
  add(f"- {k} {phase} 指令波动 {v['lang_sd_mm']:.2f}，种子波动 {v['seed_sd_mm']:.2f}，三色顺序 {v['colors_ordered']}/6，左右顺序 {v['left_above_right']}/9。")
  if v['ablate_deg']:add(f"  交换接近和搬运阶段图像引起 {v['ablate_deg']['swap_image']:.2f}° 变化，交换状态 {v['ablate_deg']['swap_q']:.2f}°。此消融为局部敏感性，未估计因果贡献。")
add(f"""
## 三维闭环

运动学采用相同初态、相机、每次执行两步和静止球。第一轮首次进入 50 mm 用时 6.8 秒，当时指尖距小于球径。14.2 秒穿红球，14.4 秒在近处出现明显闭合，19.4 秒 TCP 最近 11.27 mm，估计指尖中点距球心 9.11 mm，指尖仅隔 13.04 mm，无法容纳假设直径 44 mm 的球。27 秒检出穿桌。初始 J2、J3 超出参考限位。第二轮运动学最近 {second['minimum']:.2f} mm，几何初筛后 {second['valid_min']} mm，穿桌 {second['table'][1]} 帧、穿目标球 {second['sphere'][1]} 帧。未使用未来状态。几何筛查不能确认物理夹持，坐标与实测球心仍需标定。

Bullet 独立实验使用修正到参考范围的起点及两种相同臂身、不同初始开度的中性起点。固定三球两框，模拟图像和执行后关节反馈每五步更新，种子按轮次在六任务间配对。限速 0.2 rad/步，离散 120 Hz 碰撞检查。重力 9.81 m/s²，球 25 g，半径 22 mm，滑动摩擦 0.6、滚动摩擦 0.003，臂侧摩擦 0.85。以上及场景坐标均为假设。球为动力学刚体，机械臂按网格凸包进行运动学驱动，框、桌和非相邻自碰撞拦截，未模拟真实伺服力矩。所有原始和执行关节值均保留。

保守判定要求目标指部接触、闭合、连续 0.4 秒双指接触、持球离桌超过 20 mm、持续夹持至框上、打开释放、末秒球落框低速稳定。错碰、限位违规、拦截或明显穿透均不计。球体求解残差容差 0.5 mm，臂体碰撞检测阈值 0.15 mm。第二次起，穿透超过 0.5 mm 或连续两整块受阻，提前记录失败。失败代表案例按到达阶段、双指接触时长、筛选后最近距离选取。全部记录见 simulation/challenge/progress.json，时间截断计入分母。

任务 | 成功/次数 | 展示次序 | 最近mm | 接触秒 | 双指毫秒 | 阶段 | 违规
---|---:|---:|---:|---:|---:|---|---""")
for task,h in j['tasks'].items():
 v=h['best'];add(f"{task} | {h['passed']}/{h['tried']} | {v['attempt']} | {v['nearest']:.2f} | {v['contact'] if v['contact'] is not None else '—'} | {v['bilateral_ms']:.1f} | {v['reason']} | "+'、'.join(v['issues']))
add("""
## 失败原因与边界

21 次动力学试验中，10 次达到 378 动作上限，10 次因穿透或阻挡提前结束，另有一次 TASK-03 第四次尝试因预算截止仅执行 40 步，仍计入分母。14 次没有进入 50 mm 范围，4 次接近但没有指部接触，3 次碰到目标球但无持续双指接触。5,505 个模拟执行步中，515 个对应的原始预测超限，限幅后虚拟关节越限为 0。9 次出现桌面拦截，10 次框沿拦截，3 次发生球臂穿透（最大 1.96 mm）。没有观察到稳定夹持、持球抬升或框内释放。

1. 时间与夹爪。J6 MAE 从 3.22° 降至 2.52°，明显闭合命中却从 6/14 降至 2/14。E 共同窗口没有明显释放事件，无法据此判断释放时机改善。
2. 条件选择。三色排序两阶段均为 0/6。左右侧向排序 9/9，但搬运时只有 3/18 缩短目标框距离。输入交换提示对状态更敏感。不能认定模型理解颜色或能可靠选择白框。
3. 几何与动作。J3、J4 的共同五步误差分别由 3.21°、2.75° 降至 2.58°、2.22°，仍存在原始跳变和碰撞。J6 只作一次 π−g，归一化往返与重载通过。固件 XYZ 与 URDF 坐标存在约 124 mm 高度偏置，统一使用 URDF 参考 TCP。该偏置及仿真假设限制了真实距离解释，未证实是动作映射故障。

## 建议

优先补齐可信开合与持续夹持监督，其次减少手遮挡、测量球径和夹爪接触几何，再检验颜色与左右框的条件响应。建议先补 12 条，每任务两条，使用同布局、不同指令的对照示教。保留开合前后至少 1 秒稳定记录，避免瞬间手拨跳变。按任务检查明确的闭合与释放主边及完整五步窗口，未通过的单独隔离。F 保留为新的独立测试。暂缓第三轮训练及实机执行。

入口 index.html，训练图 loss.html，权重 checkpoints/step-0800/expert.safetensors 为完整动作专家参数，需与原始基座、train_stats.json 和 H5 配置配套使用。本轮依最终要求不生成视频。训练配置以 config.json 和后续覆盖配置 manifests/dynamic.json 为准。""")
(D/'report.md').write_text(chr(10).join(L))
