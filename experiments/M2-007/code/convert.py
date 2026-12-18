from data import *
check()
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.policies.smolvla.configuration_smolvla import SmolVLAConfig
from lerobot.datasets.feature_utils import validate_frame
cfg=SmolVLAConfig(chunk_size=50,n_action_steps=50,device="cpu")
assert list(cfg.action_delta_indices)==list(range(50))
repo="local/m3s_m2_007_derived_action"
dst=D/'DERIVED_ACTION'
old=LeRobotDataset("local/m3s_m2_observations",root=obs/'observations')
assert len(old)==479 and "action" not in old.features and old.features[STATE]['names']==NAMES
def image(i):
    a=old[int(i)]
    assert np.array_equal(a[STATE].numpy(),q[i].astype(np.float32))
    return np.rint(a[FRONT].numpy().transpose(1,2,0)*255).astype(np.uint8)
images=[image(i) for i in range(479)]
features={FRONT:dict(dtype="image",shape=(256,256,3),names=["height","width","channels"]),
    STATE:dict(dtype="float32",shape=(6,),names=NAMES),"action":dict(dtype="float32",shape=(6,),names=NAMES)}
task="Follow the demonstrated unloaded arm movement. [DERIVED_ACTION]"
if not dst.exists():
    ds=LeRobotDataset.create(repo,5,root=dst,robot_type="roarm_m3_s",features=features,use_videos=False)
    try:
        for ep,g in enumerate(groups):
            for i in g[:-1]:
                sample={FRONT:images[i],STATE:q[i].astype(np.float32),"action":q[i+1].astype(np.float32),"task":task}
                validate_frame(sample,features)
                ds.add_frame(sample)
            ds.save_episode(parallel_encoding=False)
            print("episode",ep,len(g)-1,flush=True)
    finally:ds.finalize()
ds=LeRobotDataset(repo,root=dst)
assert len(ds)==len(src)
for j,i in enumerate(src):
    a=ds[j]
    for name,k in ((STATE,i),('action',i+1)):assert np.array_equal(a[name].numpy(),q[k].astype(np.float32))
    assert np.array_equal(images[i],np.rint(a[FRONT].numpy().transpose(1,2,0)*255).astype(np.uint8))
    if j:assert (int(a['episode_index'])!=prev)==bool(i!=src[j-1]+1)
    prev=int(a['episode_index'])
print('rows verified',len(ds))
verified={}
for h in (5,50):
    block=LeRobotDataset(repo,root=dst,delta_timestamps={'action':[i/5 for i in cfg.action_delta_indices[:h]]})
    indices=windows(h)
    for i in indices:
        a=block[int(np.searchsorted(src,i))]
        assert not a['action_is_pad'].any() and tuple(a['action'].shape)==(h,6)
        assert np.array_equal(a['action'].numpy(),q[i+1:i+h+1].astype(np.float32))
    verified[str(h)]=len(indices)
dump('verified.json',dict(kind="DERIVED_ACTION",source_states=len(images),readback=len(ds),episodes=len(groups),unpadded_blocks=verified,training_started=False,hardware_approved=False))
print(verified)
