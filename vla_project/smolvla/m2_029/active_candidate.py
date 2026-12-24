"""M2-029 独立离线候选入口。保留 current.py 作为 134 mm 历史重放入口。"""
import current as model
from params import read,matrices,np,Path
def activate():
 cfg=read('fixed_136.json')
 assert cfg['decision']=='USER_FIXED_OFFLINE' and cfg['mm']['shoulder']==136
 assert cfg['status']=='HYPOTHETICAL_OFFLINE_ONLY'
 model.mm=cfg['mm'].copy()
 model.out=Path(cfg['results']).parent
 model.dyn.root=model.out
 model.dyn.configure=model.register
 return model.register(7)
if __name__=='__main__':
 x=activate()
 assert x['H']==read('height_scan/selection.json')['chosen']
 assert len(list((model.out/'TEST-7').glob('EP-*.json')))==12
 print('J2 Z mm',matrices(np.zeros(6))[2,2,3]*1000,'base offset mm',x['base'],'radius mm',x['radius'])
