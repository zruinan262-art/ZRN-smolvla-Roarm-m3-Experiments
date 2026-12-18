"""由既有 72 条示范提取固定的观测和 50 步参照。无训练，不读取设备。"""
from offline import *
import hashlib
obs=OUT.parent/'SMOL-M3S-PREP-001/v1-observation.e3qd4_33'
actual=json.loads((obs/'offline-prediction.json').read_text())
live=np.array(actual['diagnostics']['sdk_j6_only']['state_input'])
episodes=pq.read_table(DATA/'meta/episodes/chunk-000/file-000.parquet').to_pylist()
tab=pq.read_table(DATA/'data/chunk-000/file-000.parquet')
st=np.array(tab['observation.state'].to_pylist())
acts=np.array(tab['action'].to_pylist())
idx=np.array(tab['episode_index'].to_pylist())
info=json.loads((DATA/'meta/info.json').read_text())
stats=json.loads((OUT/'checkpoint-normalization.json').read_text())['policy_preprocessor_step_5_normalizer_processor.safetensors']
sd=np.array(stats['observation.state.std'])
start=np.array([e['dataset_from_index'] for e in episodes])
# 每条示范最接近当前姿态且保留整段动作的位置，不能把它当作已认证的跨机配对。
d=np.linalg.norm((st-live)/sd,axis=1)
near=np.array([i+d[i:e['dataset_to_index']-49].argmin() for i,e in zip(start,episodes)])
assert len(start)==72 and np.all(idx[near+49]==np.arange(72))
ref={'live':live.tolist(),'sd':sd.tolist(),'start_median':np.median(st[start],0).tolist(),'start_min':st[start].min(0).tolist(),'start_max':st[start].max(0).tolist(),'near_median':np.median(st[near],0).tolist(),'nearest':st[d.argmin()].tolist(),'nearest_episode':int(idx[d.argmin()]),'nearest_index':int(d.argmin()),'std_distance_min':float(d.min()),'start_std_distance_quantiles':np.quantile(d[start],[0,.25,.5,.75,1]).tolist(),'near_std_distance_quantiles':np.quantile(d[near],[0,.25,.5,.75,1]).tolist(),'within_start_range':((live>=st[start].min(0))&(live<=st[start].max(0))).tolist(),'nearest_frame_indices':near.tolist(),'source':str(DATA)}
Path('distribution.json').write_text(json.dumps(ref,indent=2))
print(ref,flush=True)
# 等距取偶数编号的36条示范。开头第10帧、最接近当前姿态的帧。交换条件仅按起始状态匹配，禁止使用动作结果挑样。
eids=np.arange(0,72,2)
plan={}
for phase,rows in [('early',start[eids]+10),('near',near[eids])]:
 z=st[rows]/sd
 dist=np.linalg.norm(z[:,None]-z[None,:],axis=-1)
 np.fill_diagonal(dist,1e6)
 donor=np.array(json.loads(subprocess.check_output(["/usr/bin/python3","-c","import sys,json;from scipy.optimize import linear_sum_assignment;print(json.dumps(linear_sum_assignment(json.load(sys.stdin))[1].tolist()))"],input=json.dumps(dist.tolist()),text=True)))
 for k,(e,i) in enumerate(zip(eids,rows)):
  assert idx[i]==idx[i+49]==e and k!=donor[k]
  plan[f'{phase}-{e:02d}']=dict(episode=int(e),row=int(i),frame=int(i-start[e]),state=st[i].tolist(),reference=acts[i:i+50].tolist(),donor=f'{phase}-{eids[donor[k]]:02d}',state_distance=float(dist[k,donor[k]]),task=episodes[e]['tasks'][0])
Path('frames').mkdir(exist_ok=True)
for cam in CAMERAS:
 key='observation.images.'+cam
 prefix='videos/'+key+'/'
 files={}
 for name,row in plan.items():
  e=episodes[row['episode']]
  p=DATA/info['video_path'].format(video_key=key,chunk_index=e[prefix+'chunk_index'],file_index=e[prefix+'file_index'])
  t=round(e[prefix+'from_timestamp']*FPS)+row['frame']
  files.setdefault(p,{}).setdefault(t,[]).append(name)
 for p,want in files.items():
  with av.open(str(p)) as c:
   stream=c.streams.video[0]
   stream.thread_type='AUTO'
   for frame in c.decode(stream):
    sec=float(frame.pts*frame.time_base)
    f=round(sec*FPS)
    if f in want:
     assert abs(sec-f/FPS)<.025
     im=frame.to_ndarray(format='rgb24')
     for name in want.pop(f):
      path=Path(f'frames/{name}-{cam}.npy')
      np.save(path,im)
      plan[name][cam]={'timestamp':sec,'shape':im.shape,'sha256':hashlib.sha256(im.tobytes()).hexdigest()}
    if not want:break
   assert not want,want
 print(cam,'ok',flush=True)
Path('plan.json').write_text(json.dumps(plan,indent=2))
