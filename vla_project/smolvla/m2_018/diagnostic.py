from pathlib import Path
import csv,json
import numpy as np
def collect(rows):
 # 与 goal16 相同的阈值，统计原始预测各轴的越限次数，不影响判定。
 hi=np.array([3.1416,1.5708,2.95,1.5708,3.1416,1.5]);lo=-hi.copy();lo[2]=-1;lo[5]=0
 count=np.zeros(6,dtype=int);maxima=np.zeros(6);steps=0
 with open('reports/attempts.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow('任务 轮次 种子 初姿 初始关节rad 初始球位m 步数 最近mm 进入50mm 触指秒 稳夹秒 抬升秒 搬运秒 释放秒 落稳秒 碰撞 穿透 球臂深度mm 环境深度mm 成功 阶段 违规 预测越限步 执行越限步 J1 J2 J3 J4 J5 J6'.split())
  for v in sorted(rows,key=lambda x:(x['attempt'],x['task'])):
   path=Path('simulation/challenge')/('%s-%02d'%(v['task'],v['attempt']))/'steps.jsonl'
   raw=np.array([z['raw'] for line in path.open() for z in json.loads(line)['steps']])
   excess=np.maximum(lo-raw,raw-hi)
   assert len(raw)==v['steps'] and (excess>1e-6).any(1).sum()==v['raw_limit_count']
   hits=(excess>1e-6).sum(0);count+=hits;maxima=np.maximum(maxima,excess.max(0));steps+=len(raw)
   w.writerow([v['task'],v['attempt'],v['seed'],v['variant'],v['initial']['q'],v['initial']['pos'],*[v[k] for k in 'steps nearest approach contact grasp lift above release settle collision penetration max_depth_mm env_mm success reason issues raw_limit_count executed_limit_count'.split()],*hits])
 return f"执行 {steps} 步，原始预测越限 {sum(v['raw_limit_count'] for v in rows)} 步，虚拟伺服执行越限 {sum(v['executed_limit_count'] for v in rows)} 步。J1 至 J6 原始越限步数依次为 {count.tolist()}，最大越界角度依次为 {np.degrees(maxima).round(3).tolist()}°。逐次明细见 reports/attempts.csv。"
