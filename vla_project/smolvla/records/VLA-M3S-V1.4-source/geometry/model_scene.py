from path_trial import *
from scipy.spatial.distance import cdist
source=Path('/mnt/f/VLA_Resources/SmolVLA/outputs/SMOL-M3S-PREP-001/v1-observation.e3qd4_33')
r=json.loads(next(source.glob('trajectory-audit.*.json')).read_text())
data=json.loads((source/'offline-prediction.json').read_text())
assert hashlib.sha256((source/'offline-prediction.json').read_bytes()).hexdigest()==r['prediction_sha256']
assert hashlib.sha256((offline/'workspace.json').read_bytes()).hexdigest()==r['workspace_sha256']
assert np.allclose(q,r['assumed_model_start_rad'])
assert len(json.loads(Path('scene.json').read_text())['boxes'])==7
result={}
for name,obj in data['diagnostics'].items():
 for tr in ['identity','wire_j6']:
  key=name+'__'+tr
  actions=np.array(obj['dataset_scale_actions'][0])
  if tr=='wire_j6':actions[:,5]=np.pi-actions[:,5]
  pts,spans=sample_path(q,actions)
  samples=scene(pts)
  old=r['scene_review'][key]['geometry']['samples']
  assert len(samples)==len(old)
  assert all(np.allclose(o['tcp_m'],n['tcp_m']) for o,n in zip(old,samples))
  tcp=np.array([s['tcp_m'] for s in samples])*1000
  res=geometry_summary(samples,spans)
  res.pop('samples')
  balls=np.array([sphere(cam,[587,749],58) for cam in [x,x2]])
  res.update(tcp_closest_mm=cdist(tcp,balls).min(0).tolist(),original_reject_counts=r['scene_review'][key]['reject_counts'])
  result[key]=res
  print(key,res['sample_count'],res['scene_pair_sample_counts'],len(res['segments_with_scene_contact']),res['tcp_closest_mm'],flush=True)
Path('model-basket-audit.json').write_text(json.dumps(result,indent=2))
