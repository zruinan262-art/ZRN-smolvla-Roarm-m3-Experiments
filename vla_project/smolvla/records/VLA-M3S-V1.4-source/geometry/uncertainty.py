"""离线校准灵敏度与名义接触姿态的角度误差分析。所有扰动均为假设。"""
from validate import *
def metrics(m):
 tcp=m[7][:3,3]
 z=min(np.min(v@u[2,:3]+u[2,3]) for v,u in zip(verts[1:],m[1:7]))
 return tcp,z
def check(s):
 return s['in_bounds'] and s['tcp_inside'] and s['height_inside'] and not (s['scene'] or s['strict_self'])
P=np.load('candidate.npz')['model_samples_rad']
summary=json.loads(Path('candidate.json').read_text())
st=summary['world_screen']['stages']
calibration={}
cases={}
ref=fk(start)
for i in range(4):
 for sign in [-1,1]:
  trial=start.copy();trial[i]+=np.deg2rad(sign)
  poses,_=sample_path(start,[trial,start])
  trial_model=fk(trial)
  calibration[f'J{i+1}_{sign:+d}']=dict(delta_tcp_mm=(metrics(trial_model)[0]-metrics(ref)[0]).tolist(),min_moving_z_mm=min(metrics(fk(t))[1] for t in poses))
  cases[f'J{i+1}_{sign:+d}']=poses
# 不把实测 J5、J6 残差当作其他轴的误差上界。对每轴同时 +/- 0.5° 作压力测试。
poses=[]
trial=P[st['pinch']['last']]
features=[]
for signs in product([-1,1],repeat=6):
 pert=trial+np.deg2rad(.5)*np.array(signs)
 m=fk(pert)
 target=tf(p,m[5])
 features.append([np.linalg.norm(target-center),metrics(m)[1],*depths(center,m)])
 poses.append(pert)
cases['perturbed']=poses
# 独立关节速度不同会令直线关节插值失效。区间端点各自先到或后到的离散组合仅是压力测试。
for tag in ['approach','return']:
 u=P[st[tag]['first']];v=P[st[tag]['last']]
 cases[tag]=[np.where(sel,u,v) for sel in product(*[([0,1] if abs(a-b)>1e-8 else [0]) for a,b in zip(u,v)])]
# 选择只用于验证新白框几何的穿框反例。
test=pose([390.,126.,45.],50,roll=np.deg2rad(15),grip=a,local=p)
cases['basket_negative_control']=[test]
samples=scene([v for vs in cases.values() for v in vs])
i=0;reports={}
for key,vs in cases.items():
 s=samples[i:i+len(vs)];i+=len(vs)
 out=dict(n=len(s),rejected=sum(not check(t) for t in s),highest_z_mm=max(t['highest_mesh_z_m'] for t in s)*1e3,min_tcp_z_mm=min(t['tcp_m'][2] for t in s)*1e3,scene_pairs=sorted(set(tuple(c) for t in s for c in t['scene'])),strict_pairs=sorted(set(tuple(c) for t in s for c in t['strict_self'])))
 if key in calibration:out.update(calibration[key])
 reports[key]=out
assert any('white_left' in pair for pair in reports['basket_negative_control']['scene_pairs'])
reports['features']={'cols':['contact_location_error_mm','min_z_mm','fixed_jaw_clearance_mm','moving_jaw_clearance_mm'],'min':np.min(features,0).tolist(),'max':np.max(features,0).tolist()}
Path('uncertainty.json').write_text(json.dumps(reports,indent=2))
for k,v in reports.items():
 if k.startswith('J'):print(k,v['rejected'],np.array(v['delta_tcp_mm']).round(2))
 else:print(k,v)
