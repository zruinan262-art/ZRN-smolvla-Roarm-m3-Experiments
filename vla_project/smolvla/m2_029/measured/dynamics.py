"""复用已有 Bullet 逐子步执行和单框评分，时间、限幅、回退与阈值保持原样。"""
from params import *
from play29 import adapted
import score28
def firstslot(b):
 return int(np.flatnonzero(b)[0])+1 if b.any() else None
def play(job):
 n,d,*extra=job;ep=d['ep'];x=configure(n);a=fk(d);r=a['ref'];rad=x['radius']
 dest=root/f'TEST-{n}'
 if extra:
  assert n==7 and extra[0] in [130,132,136]
  c.chain()[2][2][2,3]=extra[0]/1000-c.SUPPORT
  dest=root/f'photo-H{extra[0]}'
 dest.mkdir(exist_ok=True)
 path=dest/ep
 libfile=(root/'cache'/f'r{rad}.so').resolve()
 lib=ct.CDLL(str(libfile));lib.plane(1);lib.config22.argtypes=[ct.c_double]*4;lib.config22.restype=None;lib.config22(.025,.6,120,30)
 balls[0]=np.array(base[d['layout'][:2]])/1000;balls[0,2]=rad/1000;baskets[0]=np.array(base['box'])/1000
 env=dict(vars(sim16),libfile=libfile,hulls=lambda:shape(n))
 exec(inspect.getsource(sim16.Bullet).replace("Path('cache/contact16.so').resolve()","libfile"),env)
 limits=np.array(src.bounds);start=np.clip(r[0],*limits.T);engine=env['Bullet'](start)
 code=inspect.getsource(execute).replace('np.zeros(42)','np.zeros(45)').replace('out.fill(0);','out.fill(0);out[42]=10;')
 exec(code,env)
 q,steps,z=env['execute'](r,start,engine,True,limits)
 block=np.array([s['diagnostics']['block'] for s in steps])
 table=block&1>0
 if n==0:
  old=np.load('single-c/'+ep+'.npz')
  assert np.array_equal(old['block'],block) and np.allclose(q,old['q'],rtol=0,atol=1e-10)
  assert np.allclose(old['sub'],z[:,:42],atol=1e-8,rtol=0)
 # 保留原函数结果，独立检查新半径的真实抬升，禁止将低于原支撑面 +20 mm 视为成功。
 s=adapted(score28.judge)([dict(q=start,pos=balls,steps=steps)],'01')
 bits=z[:,6].astype(int);both=(bits&96)==96;lift=z[:,2]*1000-rad
 rise=any(h-l>=60 for l,h in intervals(both&(lift>=20)))
 guard=z[:,42].reshape(-1,24).min(1)*1000;bullet=z[:,44].reshape(-1,24).max(1)*1000
 assert np.all(table==((guard<.1)|(bullet>0)))
 i,k,l,h=key(d)
 first=firstslot(table);mask=np.repeat((np.arange(len(table))>=i)&(np.arange(len(table))<k),24)
 result=dict(test=n,ep=ep,first_guard_slot=first,first_Z_mm=None if first is None else guard[first-1],blocked=table.sum(),margin_only=(table&(guard>=0)&(bullet==0)).sum(),below_guard=(table&(guard<0)).sum(),bullet_only=(table&(guard>=.1)).sum(),closed=table[i:k].sum(),closed_total=k-i,peak_rise_mm=lift.max(),first_finger_s=next(((j+1)/120 for j,b in enumerate(bits) if b&96),None),both_close_ms=(both&mask).sum()*1000/120,longest_ms=max([h-l for l,h in intervals(both)]+[0])*1000/120,peak_overlap_mm=z[:,7].max()*1000,move_mm=np.linalg.norm(z[:,:3]-balls[0],axis=1).max()*1000,raw_success=s['success'],lift=rise,success=bool(s['success'] and rise),issues=s['issues'])
 np.savez_compressed(path,q=q,tcp=[c.tcp(w)*1000 for w in q],pos=np.vstack([balls[0],z[23::24,:3]])*1000,block=np.r_[0,block],guard_mm=np.r_[np.nan,guard],bullet_mm=np.r_[np.nan,bullet],sub=z)
 save(path.with_suffix('.json'),result);print(n,ep,first,result['closed'],result['blocked'],flush=True)
if __name__=='__main__':
 jobs=[(n,d) for n in [0,7,1,2,3,6] for d in meta if not (root/f'TEST-{n}'/(d['ep']+'.json')).exists()]
 with Pool(6) as pool:pool.map(play,jobs,chunksize=1)
