from audit import *
import subprocess,time
S=Path('simulation/challenge');j=read(S/'progress.json');done=read(S/'closed.json');best=read('selection.json')['best']
d=read('manifests/dynamic.json')
assert done['count']==len(j['all'])<=30 and len(j['tasks'])==6 and max(v['tried'] for v in j['tasks'].values())<=5
assert best==800 and read('manifests/reload.json')['max_delta']<1e-6
assert done['end']<=d['deadline']
assert all(v['checkpoint']==best and 0<v['steps']<=378 and v['language']==g['tasks'][v['task']]['language'] for v in j['all'])
assert len({(x['task'],x['attempt']) for x in j['all']})==len(j['all'])
for v in j['all']:
 if v['success']:assert not v['issues'] and v['settle'] and v['lift'] and v['release'] and v['above'] and v['grasp'] and v['contact']
a=read('reports/evaluation.json');w=j['tasks']['01']['best']
tot=len(j['all']);win=done['success'];n=Counter(x['reason'] for x in j['all']);issues=Counter(z for x in j['all'] for z in x['issues'])
summary=f"""M2-FAST-TRACK-015-016 / M2-016-GOAL-001 · 2026-12-19 KST

已结束。36 条示教，H5 恢复 632 个训练窗口，ABC 1977、D 699、E 577。明显释放主边 3/24。第二轮 CPU 新增 1200 步，D 最佳 800。共同五步 E 历史复评 MAE 第一轮 2.726°、第二轮最佳 2.224°，保持 0.932°。J6 平均误差下降，明显闭合命中 6/14 降至 2/14。颜色未通过，左右方向有信号，不能证明稳定选择。六任务 Bullet 动力学成功 {win}/{tot}。红球左框展示第 {w['attempt']} 次，{w['reason']}。运动学对照另计，第一轮 11.27 mm 穿球，第二轮 88.81 mm，均不能视为抓取。现有结果不支持上实机。

存档 F:/VLA_Resources/SmolVLA/M3S-SMOL-TRAIN-002/runs/M2-016/。入口 index.html，报告 reports/report.md，三维回放在页面内，动作专家 checkpoints/step-0800，代码 vla_project/smolvla/m2_016/。旧 M2-015 诊断及 M2-012～014 均保留。

暂停点为完成第二轮离线复评和挑战归档。建议先补充 12 条同场景换指令、明显开合、遮挡少的对照示教，每任务 2 条，保留 F 布局用于未来独立评估。补采、第三轮训练和实机均未启动。Demo V1 FROZEN，Action Adapter LOCKED，CLOUD-PAUSE-001 有效。"""
report=Path('reports/report.md')
report.write_text('# '+summary+chr(10)*2+f'阶段分布 {dict(n)}。违规可重叠 {dict(issues)}。'+chr(10)*2+report.read_text()+chr(10)*2)
C=Path(__file__).parent
(C/'README.md').write_text('# '+summary+chr(10)*2+"""历史脚本只作追溯。fit16.py 到 500 后按临时预算中断，dynamic16.py 恢复调度并在 1200 停止。predict16.py 同进程加载最佳专家并独立复现 D 预测，之后执行六任务和历史复评。challenge.py 管理重试，goal16.py 判定，assemble.sh 仅生成三维交互回放，按最终指令取消视频。运行依赖相邻 M2-012/code 和 M2-008 环境。不要直接重跑旧调度、临时 cap16 或覆盖已有档案。""")
for f in [C.parents[1]/'NEXT_TASK.md',C.parents[1]/'EXPERIMENTS.md']:
 old=f.read_text()
 if not old.startswith('## M2-FAST-TRACK-015-016 / M2-016-GOAL-001'):f.write_text('## '+summary+chr(10)*2+'---'+chr(10)*2+old)
files=['index.html','ui16.js','data16.js','challenge.js','reports/report.md','reports/evaluation.json','reports/language.json','reports/phases.csv','selection.json','finished.json','config.json','manifests/dynamic.json','manifests/goal.json','simulation/challenge/progress.json']
sums=[sha(Path(f))+'  '+f for f in files]
sums += [read(p)['sha']+'  '+str(p.parent/'expert.safetensors') for p in sorted(Path('checkpoints').glob('*/info.json'))]
Path('manifests/SHA256SUMS').write_text(chr(10).join(sums)+chr(10))
print(summary);print(n,issues, time.time()-d['start'])
