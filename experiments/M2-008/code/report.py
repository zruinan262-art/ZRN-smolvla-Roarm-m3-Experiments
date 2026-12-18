from pathlib import Path
import csv,json,statistics
def read(n):return json.loads(Path(n).read_bytes())
m=list(map(json.loads,Path('metrics.jsonl').read_text().splitlines()))
assert len(m)==100 and all(z['max_delta']>0 and z['grad_norm']>0 for z in m)
p=read('run_config.json')
r=read('reload.json')
d=read('delta.json')
a,b=[r[x]['held'] for x in ('before','after')]
f,g=[read(f'checkpoints/step-{i}/result.json')['probes']['fit'] for i in ['000','100']]
with open('metrics.csv','w',newline='') as h:
 w=csv.DictWriter(h,fieldnames=['label']+list(m[0]));w.writeheader()
 for z in m:w.writerow(dict(label=p['kind'],**z))
def diff(x,y):return f'{x:.5f} → {y:.5f}（{100*(y/x-1):+.1f}%）'
def loss(rows):return statistics.mean(t['loss'] for t in rows)
import numpy as np
held=read('plots/held-0.json')
windows=[held[str(i)] for i in p['holdout']]
e=np.array([np.array(w['target'])-w['state'] for w in windows])
assert e.shape==(11,10,6)
s=f"""# M2-008 空载人工拖动微调

**仅限单条轨迹的过拟合与接口验证。** DERIVED_ACTION 来源于下一帧实测姿态，没有下发控制目标。无独立示教验证。未连接设备。查看[六轴曲线和三维对比](index.html)。

|固定噪声 7008，误差单位 rad|MAE|RMSE|
|---|---|---|
|训练窗口，槽 19|{diff(f['mean_mae'],g['mean_mae'])}|{diff(f['overall_rmse'],g['overall_rmse'])}|
|同轨迹留出 11 窗口等权|{diff(a['mae'],b['mae'])}|{diff(a['rmse'],b['rmse'])}|

作为对照，若在所有未来步都预测当前实测姿态，留出 MAE 为 {abs(e).mean():.5f} rad，RMSE 为 {(e**2).mean()**.5:.5f} rad。

留出窗口内部有重叠，共 {len(p['holdout_rows'])} 个不同目标。训练和留出使用完全分离的原始观测区间 {p['slot_ranges']}，标准化参数仅用训练侧去重数据计算。下表给出留出结果。

|轴|MAE|RMSE|预测范围，微调前 → 微调后|
|---|---|---|---|
"""
for j,n in enumerate(['底座','肩','肘','腕俯仰','腕旋转','夹爪开度']):
 def rng(t):return ' ～ '.join(f'{z:.5f}' for z in t['ranges'][j])
 s+=f"|J{j+1} {n}|{diff(a['joint_mae'][j],b['joint_mae'][j])}|{diff(a['joint_rmse'][j],b['joint_rmse'][j])}|{rng(a)} → {rng(b)}|\n"
s+=f"""
## 训练与复核

- M2-007 共 407 条，隔离 URDF 45 条、固件限幅 4 条，交集 0，剩余 358 条，未裁剪。再排除起点越限或单轴跳变超过 0.20 rad 的样本，剩 304 条。完整 10 步窗口 244 → 213 → 77，训练 66，留出 11。严格筛选后 50 步仅 3 窗。
- 使用本地 SmolVLA 基座，原 50 步权重兼容 10 步配置。5 Hz，未来 2 秒，批量 1，无填充。任务为 “{p['task']}”
- 首步 Loss {m[0]['loss']:.6f}，裁剪前梯度范数 {m[0]['grad_norm']:.5f}。与基线逐元素比较，首步改变 {d['1']['changed']:,} 个参数，末步改变 {d['100']['changed']:,} 个，最大绝对变化 {d['100']['max_abs']:.7f}。冻结参数版本未变化。
- 首末 10 步平均 Loss {diff(loss(m[:10]),loss(m[-10:]))}。批次及噪声有变化，比较预测请参考固定输入误差。
- 本地 PyTorch {p['torch']}，独立环境只读复用依赖。CPU 平均每步 {statistics.mean(t['seconds'] for t in m):.2f} 秒，峰值 RSS {max(t['peak_rss_mib'] for t in m)/1024:.2f} GiB。未测 GPU 显存。逐步日志见 metrics.csv 和 tensorboard/。
- 用原基座、run_config.json 和 expert.safetensors 独立重载，固定样本最大复现误差 {max(max(r[k]['reload_max_error'].values()) for k in ('before','after')):.8g} rad。检查点 0、1、10、50、100 仅保存动作专家及相关状态。复核命令为 `bash run.sh code/reload008.py`，会刷新离线推理结果。
"""
Path('report.md').write_text(s)
print(s)
