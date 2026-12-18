from world import *
from PIL import Image
T=Path('../M2-013')
def pose(q):
 mats=c.fk(q)
 tip=mats['gripper_link']@np.array([.067,-.005,-.019,1])
 return dict(q=np.degrees(q).round(5).tolist(),m=[mats[k].T.flatten().round(7).tolist() for k in c.NODES],tcp=c.tcp(q).round(7).tolist(),tip=tip[:3].tolist())
def block(ep,slot,options,mode='E',raw_y=None):
 name=ep+'-'+str(slot);task=read(R/ep/'task.json')
 r=lines(R/ep/'sync.jsonl');m=read('cache/'+ep+'.json');im=np.load('cache/'+ep+'.npy',mmap_mode='r')
 Image.fromarray(im[m[str(slot)][0]]).save(U/'visual'/(name+'.png'))
 q=r[slot]['state']['q'];s=read('audit/stages.json')[ep]['slots']
 stage=['接近','抓取','抬升','搬运','释放','撤离'][min(range(6),key=lambda k:abs(slot-s[k]))] if slot>=s[1]-10 else '接近'
 if raw_y is None:raw_y=[e['state']['q'] for e in r[slot+1:slot+11] if e['paired_index'] is not None]
 assert len(raw_y)==10
 return dict(ep=ep,slot=slot,layout=task['layout'],task=task['code'],lang=task['language'],stage=stage,img='visual/'+name+'.png',mode=mode,traces={k:[pose(q)]+[pose(y) for y in arr] for k,arr in dict(human=raw_y,**options).items()})
def publish(blocks,best,summary):
 (U/'data.tmp').write_text('const dataset='+json.dumps(dict(items=blocks,best=best,summary=summary),ensure_ascii=False,allow_nan=False,separators=(',',':'))+';')
 (U/'data.tmp').replace(U/'data.js')
def mat(f):return np.load(U/(f+'.npz'))['pred']
def preview():
 publish([block('EP-000031',0,{str(n):mat(f'preview-{n}')[0] for n in [0,100]},'预览 · D 首帧 · 非评分')],100,'第 100 步预览 · 训练仍在进行。初始姿态不一定在合格训练区间内。')
def final():
 n=read(U/'selection.json')['best'];d=Path('lerobot_v3/test');rows=lines(d/'source.jsonl')
 idx=read(U/'E18.json')['ids'];pred={str(k):mat(f'E18-{k}') for k in [0,100,300,500,750,1000]}
 blocks=[block('EP-000038',0,{str(k):mat(f'initial-{k}')[0] for k in [0,n]},'E 首帧 · 非评分')]
 for j,i in enumerate(idx):
  r=rows[i];blocks.append(block(r['episode'],r['slot'],{k:v[j] for k,v in pred.items()},'E 合格窗口'))
 publish(blocks,n,'D 固定窗口选择微调检查点。E 首帧单独展示，所有视图只读。')
if __name__=='__main__':
 if 'preview' in sys.argv:preview()
 else:final()
