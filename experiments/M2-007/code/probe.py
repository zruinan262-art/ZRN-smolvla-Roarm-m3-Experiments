from data import *
from types import SimpleNamespace
from model_core import batch_of,CAM1,CANDY,SmolVLAConfig,make_pre_post_processors,TOKENS
from lerobot.datasets.lerobot_dataset import LeRobotDataset
import torch
check()
torch.set_num_threads(2)
cfg=SmolVLAConfig.from_pretrained(str(CANDY),local_files_only=True)
cfg.device="cpu"
assert cfg.chunk_size==50 and cfg.n_action_steps==50 and not cfg.use_delta_joint_actions_aloha and not cfg.adapt_to_pi_aloha
assert cfg.action_feature.shape[0]==cfg.input_features[STATE].shape[0]==6
stats={k:{'mean':x.mean(0).astype('float32'),'std':x.std(0).astype('float32')} for k,x in [(STATE,q[src]),('action',q[src+1])]}
assert all(min(s["std"])>1e-7 for s in stats.values())
pre,post=make_pre_post_processors(cfg,str(CANDY),preprocessor_overrides={
    'device_processor':{'device':'cpu'},'tokenizer_processor':{'tokenizer_name':str(CANDY/'tokenizer')},
    'rename_observations_processor':{'rename_map':{FRONT:CAM1}},'normalizer_processor':{'stats':stats}},
    postprocessor_overrides={'device_processor':{'device':'cpu'},'unnormalizer_processor':{'stats':{'action':stats['action']}}})
old=LeRobotDataset("local/m3s_m2_observations",root=obs/'observations')
results=[]
for i in windows(50):
    a=q[i+1:i+51]
    b=batch_of(SimpleNamespace(pre=pre,device='cpu'),old[i][FRONT],q[i],task="Follow the demonstrated unloaded arm movement. [DERIVED_ACTION]",actions=a,pad=[False]*50)
    assert tuple(b['action'].shape)==(1,50,6) and tuple(b[CAM1].shape)==(1,3,256,256)
    assert all(torch.isfinite(t).all() and t.device.type=='cpu' for t in b.values() if torch.is_tensor(t))
    err=np.abs(b['action'][0].numpy()-(a-stats['action']['mean'])/(stats['action']['std']+1e-8)).max()
    print('err',err)
    assert err<.001
    results.append(int(slot[i]))
dump('processor.json',dict(model=str(CANDY),type='DERIVED_ACTION',device='cpu',slot_starts=results,shapes={k:list(v.shape) for k,v in b.items() if torch.is_tensor(v)},policy_loaded=False,training=False))
print(results)
