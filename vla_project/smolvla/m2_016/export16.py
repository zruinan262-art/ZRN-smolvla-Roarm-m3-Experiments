from audit import *
from common import FRONT,STATE,NAMES
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.feature_utils import validate_frame
import time,sys
plan=read('manifests/run_plan.json')
features={FRONT:dict(dtype='image',shape=(256,256,3),names=['height','width','channels']),STATE:dict(dtype="float32",shape=(6,),names=NAMES),'action':dict(dtype="float32",shape=(6,),names=NAMES)}
base=Path('datasets');base.mkdir(exist_ok=True)
for split in sys.argv[1:] or splits:
 repo='local/m3s_m2_016_'+split;dst=base/split
 if (dst/'provenance.json').exists():continue
 assert not dst.exists()
 idx=[];windows=[];t=time.time();last=None
 ds=LeRobotDataset.create(repo,5,root=dst.resolve(),robot_type="roarm_m3_s",features=features.copy(),use_videos=False)
 try:
  for ep,run in enumerate(plan[split]):
   name=run['episode']
   if name!=last:
    meta=read('../M2-012/cache/'+name+'.json');rgb=np.load('../M2-012/cache/'+name+'.npy',mmap_mode='r')
    source=lines(R/name/'sync.jsonl');last=name
   for i in range(run['start'],run['end']):
    item,target=source[i:i+2]
    pixels=rgb[meta[str(i)][0]].copy()
    frame={FRONT:pixels,STATE:np.float32(item['state']['q']),'action':np.float32(target['state']['q']),'task':run['language']}
    validate_frame(frame,features)
    ds.add_frame(frame)
    if i+5<=run['end']:windows.append(len(idx))
    def stamp(x):return [x['tx_ns'],x['rx_ns'],x['camera']['camera_ns']]
    idx.append(dict(segment=ep,episode=name,slot=i,to_slot=i+1,task=run['task'],layout=run['layout'],language=run['language'],source_ns=stamp(item),target_ns=stamp(target),image=item['image'],image_sha256=item['image_sha256'],rgb_sha256=meta[str(i)][5],kind='DERIVED_ACTION',mode='HUMAN_ASSISTED',commanded=False))
   ds.save_episode(parallel_encoding=False)
   if ep%5==0:print(split,ep,len(idx),time.time()-t)
 finally:ds.finalize()
 assert len(windows)==sum(v['windows'] for v in plan[split])
 with open(dst/'source.jsonl','w') as f:
  for row in idx:f.write(json.dumps(row)+'\n')
 dump(dst/'window_starts.json',windows)
 dump(dst/'provenance.json',dict(repo_id=repo,split=split,kind='DERIVED_ACTION',mode='HUMAN_ASSISTED',training_eligible=(split=="train"),hardware_approved=False,commanded=False,labels='q(t+1) measured absolute rad; J6 opening = pi - g',clock='source.jsonl: tx, rx, camera in host monotonic ns; LeRobot timestamps = nominal 5 Hz segment grid',rows=len(idx),windows=len(windows),chunk_size=5,source_episodes=len(set(r['episode'] for r in idx)),segments=plan[split],stats_for_policy='../../train_stats.json',window_selector='window_starts.json only; no padded or cross-segment actions'))
 print('DONE',split,len(idx),len(windows),time.time()-t)
