import time,sys,os,json
from pathlib import Path
from model_core import local_policy,batch_of,predict,CANDY,memory,torch,read,sha,np
from checkpoints import seed_all,optimizers
from safetensors.torch import save_file,load_file
from common import STATE,FRONT
from types import SimpleNamespace
O=Path.cwd()
assert O.name=="M2-008" and Path(sys.prefix)==O/'env'
def put(name,x):
 p=O/name; temp=p.with_suffix('.pending')
 temp.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2));temp.replace(p)
def load():
 print('TORCH',torch.__version__,torch.version.cuda,torch.cuda.is_available(),flush=True)
 seed_all(8008)
 plan=read(O/'plan.json')
 device="cuda" if torch.cuda.is_available() and os.getenv('CPU')!='1' else "cpu"
 if device=='cuda':torch.cuda.reset_peak_memory_stats()
 print("load",device, CANDY)
 b=local_policy(CANDY,device=device,stats=plan['stats'],expert_only=True,fp32=True)
 cfg=b.policy.config
 assert cfg.chunk_size==50 and b.policy.model.config is cfg
 cfg.chunk_size=cfg.n_action_steps=10
 print(memory(b.policy))
 return b,plan
