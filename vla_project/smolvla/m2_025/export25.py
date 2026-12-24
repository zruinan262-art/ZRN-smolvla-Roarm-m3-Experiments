"""从同一份已封存双路索引导出三组，按布局分离，故障样本仅供合成回读。"""
from pathlib import Path
import os,sys,json,hashlib,cv2,numpy as np
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.datasets.feature_utils import validate_frame
from collections import defaultdict
def read(path):return json.loads(path.read_text())
def lines(path):return list(map(json.loads,path.read_text().splitlines()))
mode='PHONE_TELEOP' if os.environ.get('M2_MODE')=='PHONE_TELEOP' else 'HUMAN_ASSISTED'
groups={'A':['front'],'B':['wrist'],'C':['front','wrist']}
state='observation.state';prefix='observation.images.'
def image(path,r,key,cfg):
 b=(path/r[key]['image']).read_bytes()
 assert hashlib.sha256(b).hexdigest()==r[key]['sha256']
 x,y,w,h=cfg[key]['roi'];img=cv2.imdecode(np.frombuffer(b,np.uint8),1)[y:y+h,x:x+w]
 scale=256/max(h,w);W,H=round(w*scale),round(h*scale)
 pix=np.zeros((256,256,3),np.uint8);i,j=(256-H)//2,(256-W)//2
 pix[i:i+H,j:j+W]=cv2.resize(img,(W,H),interpolation=cv2.INTER_AREA)[:,:,::-1]
 return pix
def plan(root):
 sets=defaultdict(list)
 for d in sorted(root.iterdir()):
  if not (d/'outcome.json').is_file():continue
  t=read(d/'task.json');cfg=t['cameras']
  if 'wrist' not in cfg:continue
  if t['source']!='REAL_DUAL_CAMERA_DEMONSTRATION' or read(d/'outcome.json')['outcome']!='成功':continue
  assert t['mode']==mode
  split=t['split']
  if split not in ('candidate',):continue
  sync=lines(d/'sync.jsonl')
  for a,b in read(d/'segments.json')['runs_inclusive']:
   seg=[]
   for j in range(a,b):
    r,n=sync[j:j+2]
    assert r['ok'] and n['ok'] and r['slot']+1==n['slot'] and r['front']['sha256']!=r['wrist']['sha256']
    def stamp(z):return [z['tx_ns'],z['rx_ns'],z['front']['camera_ns'],z['wrist']['camera_ns']]
    seg.append(dict(episode=d.name,source=t['source'],slot=j,to=j+1,task=t['language'],layout=t['layout'],split=split,ns=stamp(r),next_ns=stamp(n),q=r['state']['q'],action=n['state']['q'],window10=j+10<=b))
   if seg:sets[split].append(seg)
 return sets
def convert(root,dst):
 for split,segs in plan(root).items():
  if len(sys.argv)>4 and split!=sys.argv[4]:continue
  for name,views in groups.items():
   path=(dst/name/split).resolve()
   assert not path.exists()
   feat={prefix+k:dict(dtype='image',shape=(256,256,3),names=['height','width','channels']) for k in views}
   for k in [state,'action']:feat[k]=dict(dtype='float32',shape=(6,),names=['J1','J2','J3','J4','J5','J6_opening'])
   repo=f'local/m3s025_{name}_{split}'
   ds=LeRobotDataset.create(repo,5,root=path,robot_type='roarm_m3_s',features=feat.copy(),use_videos=False)
   try:
    for seg in segs:
     d=root/seg[0]['episode'];cfg=read(d/'task.json')['cameras'];rows=lines(d/'sync.jsonl')
     for r in seg:
      frame={prefix+k:image(d,rows[r['slot']],k,cfg) for k in views}
      frame.update({state:np.float32(r['q']),'action':np.float32(r['action']),'task':r['task']})
      validate_frame(frame,feat);ds.add_frame(frame)
     ds.save_episode(parallel_encoding=False)
   finally:ds.finalize()
   (path/'provenance.json').write_text(json.dumps(dict(repo=repo,segments=segs,kind='DERIVED_ACTION',mode=mode,commanded=False,training_eligible=False)))
   print(name,split,len(segs),sum(map(len,segs)))
def verify(root,dst):
 from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
 from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
 from lerobot.configs.types import PolicyFeature,FeatureType
 from types import SimpleNamespace
 out=[]
 for split,segs in plan(root).items():
  if len(sys.argv)>4 and split!=sys.argv[4]:continue
  for name,views in groups.items():
   path=(dst/name/split).resolve();meta=read(path/'provenance.json')
   assert meta['segments']==segs
   ds=LeRobotDataset(meta['repo'],root=path,download_videos=False)
   cfg=SmolVLAConfig(input_features={prefix+k:PolicyFeature(FeatureType.VISUAL,(3,256,256)) for k in views})
   idx=0
   for ep,seg in enumerate(segs):
    d=root/seg[0]['episode'];cams=read(d/'task.json')['cameras'];rows=lines(d/'sync.jsonl')
    for j,r in enumerate(seg):
     f=ds[idx];idx+=1
     assert int(f['episode_index'])==ep and int(f['frame_index'])==j and abs(float(f['timestamp'])-j/5)<1e-5 and 'task_index' in f and f['task']==r['task']
     assert np.allclose(f[state],r['q']) and np.allclose(f['action'],r['action'])
     for k in views:
      assert np.array_equal(np.rint(f[prefix+k].numpy().transpose(1,2,0)*255),image(d,rows[r['slot']],k,cams))
     if not j:
      imgs,masks=SmolVLAPolicy.prepare_images(SimpleNamespace(config=cfg),{prefix+k:f[prefix+k][None] for k in views})
      assert len(imgs)==len(views) and all(m.item() for m in masks)
   assert idx==len(ds)
   out.append([name,split,len(segs),idx,sum(r['window10'] for s in segs for r in s)])
 print(out);(dst/'verified.json').write_text(json.dumps(out))
if __name__=='__main__':
 {'export':convert,'verify':verify}[sys.argv[1]](Path(sys.argv[2]),Path(sys.argv[3]))
