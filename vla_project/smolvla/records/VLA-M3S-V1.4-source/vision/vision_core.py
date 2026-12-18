"""VLA-M3S-V1.4。所有数据与推理留在本地 CPU。没有控制端点。"""
from m3s_v1_predict import *
from datetime import datetime,timezone
from functools import lru_cache
folder=Path(__file__).parent
obs=OBSERVATIONS/'v1-observation.e3qd4_33'
raw=json.loads((obs/'offline-prediction.json').read_text())
assert hashlib.sha256((obs/'raw.jpg').read_bytes()).hexdigest()==raw['raw_sha256']
assert hashlib.sha256((obs/'observation.json').read_bytes()).hexdigest()==raw['observation_sha256']
roi=load_roi(CAM/'roi.json')
assert roi.xywh==(800,4,1088,1055)
real=roi.apply(np.asarray(Image.open(obs/'raw.jpg').convert('RGB'))).copy()
sdk=raw['diagnostics']['sdk_j6_only']['state_input']
out=folder/'additional'
out.mkdir(exist_ok=True)
torch.set_num_threads(3)
config=SmolVLAConfig.from_pretrained(str(MODEL),local_files_only=True)
config.device='cpu'
config.vlm_model_name=str(BACKBONE)
config.load_vlm_weights=False
policy=SmolVLAPolicy.from_pretrained(str(MODEL),config=config,local_files_only=True,strict=True).eval()
pre,post=make_pre_post_processors(config,str(MODEL),preprocessor_overrides={'device_processor':{'device':'cpu'},'tokenizer_processor':{'tokenizer_name':str(MODEL/'tokenizer')}})
stop=datetime.fromisoformat('2026-12-17T00:06:30+09:00').timestamp()
def predict(key,task,state,seed,front,wrist=None,**labels):
 dest=out/(key+'.json')
 if dest.exists():return
 if time.time()>stop-15:raise SystemExit('time budget reached')
 torch.manual_seed(seed)
 policy.reset()
 b={'task':task,'observation.state':torch.tensor(state,dtype=torch.float32)}
 hashes={}
 for name,im in [('front',front),('wrist',wrist)]:
  if im is None:continue
  hashes[name]=hashlib.sha256(im.tobytes()).hexdigest()
  b['observation.images.'+name]=torch.from_numpy(np.ascontiguousarray(im)).permute(2,0,1).float()/255
 t=time.perf_counter()
 with torch.inference_mode():
  a=post(policy.predict_action_chunk(pre(b)))[0].cpu().numpy()
 elapsed=time.perf_counter()-t
 assert a.shape==(50,6) and np.isfinite(a).all()
 record=dict(key=key,labels=labels,seed=seed,task=task,state=state,image_sha256=hashes,seconds=elapsed,model=str(MODEL),actions=a.tolist(),actuator_commands=0)
 tmp=dest.with_suffix('.tmp')
 tmp.write_text(json.dumps(record,allow_nan=False));tmp.rename(dest)
 print(datetime.now().isoformat(timespec='seconds'),key,round(elapsed,2),flush=True)
