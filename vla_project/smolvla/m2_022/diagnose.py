"""M2-022 仅加载历史 NPZ，所有动力学由独立进程内 Bullet 产生。"""
from sim16 import *
from geometry16 import jaw
from goal16 import judge
from multiprocessing import Pool
from scipy.spatial import ConvexHull
import json
old=Path('../M2-021')
rows=read(old/'matched.json')
pilot=['EP-000031','EP-000002','EP-000042']
mesh=[(k,p[ConvexHull(p).vertices]) for k,p in hulls()[2:]]
def bottom(m):
 return np.array([np.min(p@m[k,2,:3])+m[k,2,3] for k,p in mesh])
def intervals(ok):
 e=np.diff(np.r_[False,ok,False].astype(int))
 return list(zip(np.where(e==1)[0],np.where(e==-1)[0]))
def first(mask,hz):
 return (int(np.argmax(np.asarray(mask)!=0))+1)/hz if np.any(mask) else None
def simulate(pair):
 ep,case=pair
 v=next(r for r in rows if r['ep']==ep)
 a=dict(np.load(old/'matched'/(ep+'.npz')))
 task=v['task'];i=(int(task)-1)//2
 ref=a['ref'];balls[:]=a['pos'][0]
 hz=240 if case=='fine' else 120;n=hz//5
 lib=ct.CDLL(str(Path('cache/contact16.so').resolve()))
 lib.plane(int(case in ('guard','candidate','factory','pieces')))
 separate=case in ('split','candidate','factory','pieces')
 shoulder=c.chain()[2][2];shoulder[2,3]=.05496 if case=='factory' else .051959
 lib.config22.argtypes=[ct.c_double]*4;lib.config22.restype=None
 lib.config22(.0125 if case=='light' else .025,.9 if case=='grip' else .6,hz,60 if case=='solver' else 30)
 q=np.clip(ref[0],*lim.T);start=q.copy();engine=Bullet(q)
 engine.lib.tick.argtypes=[ct.c_void_p]*4
 steps=[];trace=[];actual=[q];out=np.zeros(42)
 for y in ref[1:]:
  t=q+np.clip(np.clip(y,*lim.T)-q,-.2,.2)
  if case=='lag':t=q+.8*(t-q)
  if case=='bias':t[-1]=np.clip(t[-1]-.01534,0,lim[-1,1])
  back=q;block=0;seq=[]
  for j in range(1,n+1):
   f=j/n
   if case=='ease':f=f*f*(3-2*f)
   x=q+f*(t-q)
   if block:
    x[:-1]=back[:-1]
    if not separate:x=back
   m=matrices(x);out.fill(0);alt=None
   if separate and not block:
    u=back.copy();u[-1]=x[-1];alt=matrices(u)
   flag=engine.lib.tick(engine.obj,m.ctypes.data,out.ctypes.data,None if alt is None else alt.ctypes.data)
   if not flag:back=x
   elif out[29]:back=u
   block|=flag
   seq.append(out.copy())
  q=back;actual.append(q);z=np.array(seq);trace.append(z)
  b=z[:,:24].reshape(n,3,8)
  d=dict(block=block,requested=t,environment_overlap_mm=z[:,26].max()*1000,contact_bits=b[:,:,6].astype(int).T.tolist(),depth_mm=b[:,:,7].max(0)*1000,vel=b[-1,:,3:6],pos=b[-1,:,:3])
  steps.append(dict(q=q,tcp=c.tcp(q),pos=d['pos'],diagnostics=d,raw=y))
 # 240 Hz 只做敏感性诊断，按实际时间统计连续接触。
 s=judge([dict(q=start,pos=balls,steps=steps)],task) if hz==120 else {}
 z=np.vstack(trace);b=z[:,8*i:8*i+8];bits=b[:,6].astype(int)
 both=(bits&96)==96;runs=intervals(both);L,H=max(runs or [(0,0)],key=lambda x:x[1]-x[0])
 tcp=np.array([c.tcp(x) for x in actual]);q=np.array(actual);pos=b[n-1::n,:3];bl=np.array([x['diagnostics']['block'] for x in steps])
 if case=='base':
  assert np.allclose(a['q'],q) and np.allclose(a['pos'][1:,i],pos,atol=1e-6),ep
 err=np.linalg.norm(tcp-a['xyz'],axis=1)*1000
 close=(a['phase'][1:]==2)&a['ok'][1:];k=np.where(close)[0][-1]+1
 center,span=map(np.array,zip(*map(jaw,q)))
 low=np.array([bottom(matrices(x)) for x in q])*1000
 dist=np.linalg.norm(center[1:]-pos,axis=1)*1000
 near=np.linalg.norm(tcp[1:]-pos,axis=1)<.05
 aligned=near&(dist<=22)&(span[1:]>=.044)
 # 额外诊断阶段，保持原 judge 的所有否决项
 lift=False
 for l,h in runs:
  for left,right in intervals(b[l:h,2]>=.042):
   if right-left<hz//2:continue
   ix=np.arange((l+left)//n+1,(l+right)//n+1)
   if len(ix) and (tcp[ix,2]-tcp[l//n,2]>=.015).all() and dist[ix-1].max()<33:lift=True
 flags=[near.any(),aligned.any(),both.any(),s.get('grasp')!=None,lift,s.get('above')!=None,s.get('settle')!=None,s.get('success',False) and np.linalg.norm(tcp[-1]-pos[-1])>.05]
 mask=bl&1;force=z[:,30+4*i:34+4*i]
 vel=np.linalg.norm(b[:,3:6],axis=1)
 lag=min(range(-5,6),key=lambda d:np.linalg.norm(tcp[5+d:len(q)-5+d]-a['xyz'][5:-5]))
 result=dict(ep=ep,case=case,task=task,stages=np.logical_and.accumulate(flags).tolist(),independent=np.array(flags,bool).tolist(),issues=s.get('issues'),strict=s.get('success'),tcp=err[a['ok']].mean(),integral=err[a['ok']].sum()/5,lag_s=lag/5,first=first(mask,5),blocks=int(mask.sum()),blockedClose=int(mask[close].sum()),j6=np.degrees(abs(q[1:,5]-ref[1:,5]))[close].mean(),gap=1000*span[k],center=dist[k-1],clearance=low.min(),fixed=first(bits&32,hz),moving=first(bits&64,hz),both_ms=float(H-L)*1000/hz,loss_s=float(H)/hz if H and H<len(z) else None,peak_N=force.max(0).tolist(),maxspeed=vel.max(),rise=b[:,2].max()*1000-22,depth=b[:,7].max()*1000,contact=first(bits&96,hz),startClose=(np.where(close)[0][0]+1)/5,loaded_ms=float(((force[:,0]>0)&(force[:,2]>0)).sum())*1000/hz)
 Path(case).mkdir(exist_ok=True)
 np.savez_compressed(Path(case)/ep,q=q,limited=[x['diagnostics']['requested'] for x in steps],tcp=tcp,block=bl,err=err,low=low,dist=dist,span=span,sub=z,hz=hz)
 print(ep,case,*[round(result[k],2) for k in ['j6','both_ms','rise','depth']],flush=True)
 return result
if __name__=='__main__':
 cases=sys.argv[1:]
 jobs=[(ep,k) for k in cases for ep in (pilot if k not in ('base','split','candidate') or 'pilot' in sys.argv[0] else [v['ep'] for v in rows if k=='candidate' or v['ep'] not in pilot])]
 with Pool(4) as pool:dump('pilot.json' if 'pilot' in sys.argv[0] else cases[0]+'.json',pool.map(simulate,jobs))
