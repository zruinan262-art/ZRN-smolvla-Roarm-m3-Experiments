"""附加图像内目标位移试验。仅改变内存中的策略输入，不把反事实输入当作真实证据。"""
from vision_core import *
from hashlib import sha256
# 交换球和附近空桌的等尺寸区域，不改动状态、角度、任务或随机噪声。无图片写出。
spots={'left':(470,749),'right':(704,749),'upper':(587,632),'lower':(587,866)}
for seed in [SEED,SEED+1,SEED+2]:
 for ori,turn in [('original',0),('cw90',-1)]:
  for name,(u,v) in spots.items():
   test=real.copy()
   test[705:793,543:631]=real[v-44:v+44,u-44:u+44]
   test[v-44:v+44,u-44:u+44]=real[705:793,543:631]
   predict(f'shift-{ori}-{seed}-{name}',TASK,sdk,seed,np.rot90(test,turn),changed='swap88',xy=[u,v],orientation=ori)
# 固定单路条件；同一图像用数据集任务和 V1 任务进行对比。用最邻近的源帧做状态/图像交叉。
plan=json.loads((folder/'plan.json').read_text())
sd=np.array(json.loads((folder/'distribution.json').read_text())['sd'])
rank=lambda k:np.linalg.norm((np.array(plan[k]['state'])-np.array(sdk))/sd)
for phase in ['early','near']:
 for k in sorted([k for k in plan if k.startswith(phase)],key=rank)[:3]:
  row=plan[k];seed=SEED+row['episode']
  picture=np.load(folder/f'frames/{k}-front.npy')
  assert sha256(picture.tobytes()).hexdigest()==row['front']['sha256']
  # 源图+源状态复用主对照；相同种子中其余三格形成配对。
  for name,img,st in [('source-live',picture,sdk),('live-source',real,row['state']),('live-live',real,sdk)]:
   predict(f'cross-{k}-{name}',row['task'],st,seed,img,condition=name,partner=k)
  if seed not in [SEED,SEED+1,SEED+2]:
   predict(f'cross-{k}-v1',TASK,sdk,seed,real,condition='v1',partner=k)
print('complete')
