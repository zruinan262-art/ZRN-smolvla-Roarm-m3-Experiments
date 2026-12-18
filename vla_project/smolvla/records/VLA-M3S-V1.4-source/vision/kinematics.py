"""只在归档数据上检验动作是目标还是增量，区分同机统计与跨机标定。"""
from offline import *
actual=OUT.parent/'SMOL-M3S-PREP-001/v1-observation.e3qd4_33'
src=pq.read_table(DATA/'data/chunk-000/file-000.parquet')
idx=np.array(src['episode_index'].to_pylist())
st=np.array(src['observation.state'].to_pylist()); u=np.array(src['action'].to_pylist())
p=json.loads((actual/'offline-prediction.json').read_text())
limits=np.array(p['urdf_position_limits_rad'])
live=np.array(p['diagnostics']['sdk_j6_only']['state_input'])
names=p['source_order']
def per_axis(a):return dict(zip(names,a.tolist()))
def avg(x):return per_axis(np.mean(abs(x),0))
def summarize(s):
 return dict(min=per_axis(s.min(0)),p50=per_axis(np.median(s,0)),max=per_axis(s.max(0)))
rows={}
# 每个滞后均剔除跨条目点。用状态保持基线检验绝对位置假设的实际预测力。
for lag in [1,2,3,4,5,6,8,10]:
 i=np.flatnonzero(idx[:-lag]==idx[lag:])
 change=st[i+lag]-st[i]
 err=u[i]-st[i+lag]
 drive=u[i]-st[i]
 dynamic={}
 for k,name in enumerate(names):
  mask=np.abs(change[:,k])>.02
  if not mask.any():continue
  dynamic[name]=dict(count=int(mask.sum()),sign_agreement=float(np.mean(change[mask,k]*drive[mask,k]>0)),mae_abs=float(np.abs(err[mask,k]).mean()),mae_hold=float(abs(change[mask,k]).mean()))
 rows[lag]=dict(count=len(i),position_mae=avg(err),delta_mae=avg(u[i]-change),hold_mae=avg(change),opposite_sign_mae=avg(-u[i]-st[i+lag]),dynamic=dynamic)
start=np.r_[0,np.flatnonzero(idx[1:]!=idx[:-1])+1]
mark=(st[start]<limits[:,0])|(st[start]>limits[:,1])
# 比较演示开头与当前帧；禁止裁剪越限值后再做对照。
initial_actions=u[start[:,None]+np.arange(50)]
change=initial_actions[:,1:]-initial_actions[:,:-1]
d0=initial_actions[:,0]-st[start]
state_sd=np.array(json.loads(Path('distribution.json').read_text())['sd'])
ds=np.linalg.norm((st-live)/state_sd,axis=1)
i=np.where(idx[:-49]==idx[49:])[0]
nearest=i[np.argsort(ds[i])[:100]]
# 对比模型输出与数据集中真实相邻动作，判断是否单靠放慢即可解决空间偏差。
pred=np.array(p['diagnostics']['sdk_j6_only']['dataset_scale_actions'][0])
predstep=np.diff(np.vstack([live,pred]),axis=0)
jumps=np.abs(np.diff(u,axis=0)[np.diff(idx)==0])
summary=dict(source=str(DATA),units='dataset units; candidate radians',lag_frames=rows,episode_starts=summarize(st[start]),start_outside_urdf=per_axis(mark.sum(0)),any_start_outside=int(mark.any(1).sum()),source_first_action_delta=summarize(d0),first50_with_joint_violations=int(np.any((initial_actions<limits[:,0])|(initial_actions>limits[:,1]),axis=(1,2)).sum()),nominal_screen_rad_s=.1,source_first49_internal_speed_over_fraction=float(np.mean(np.max(abs(change),axis=-1)*FPS>.1)),all_internal_speed_over_fraction=float(np.mean(jumps.max(1)*FPS>.1)),all_internal_speed_quantiles=np.quantile(jumps.max(1)*FPS,[.25,.5,.75,.95]).tolist(),nearest100_episode_count=int(len(set(idx[nearest]))),nearest100_first_target_bias=summarize(u[nearest]-st[nearest]),live_first_jump=per_axis(predstep[0]),live_first_rate=per_axis(abs(predstep[0])*FPS),live_min_duration_at_screen_s=float(abs(predstep).max(1).sum()/.1),source_min_duration_at_screen_s_median=float(np.median(np.abs(np.concatenate((d0[:,None,:],change),axis=1)).max(-1).sum(-1)/.1)),actuator_commands=0)
Path('mapping.json').write_text(json.dumps(summary,indent=2))
print('pos,delta,hold (one frame)',[list(rows[1][k].values()) for k in ['position_mae','delta_mae','hold_mae']])
print('sign dynamic 5',[round(v['sign_agreement'],3) for v in rows[5]['dynamic'].values()])
print('violate',summary['any_start_outside'],summary['first50_with_joint_violations'],summary['start_outside_urdf'])
for k in ['source_first49_internal_speed_over_fraction','all_internal_speed_over_fraction','all_internal_speed_quantiles','live_min_duration_at_screen_s','source_min_duration_at_screen_s_median']:print(k,summary[k])
