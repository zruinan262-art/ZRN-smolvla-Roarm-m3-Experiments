"""统计有序阶段。原判定与接触事件分开保留，按有效示教轴计算误差。"""
from diagnose import *
cases=read('pilot.json')+read('base.json')+read('guard.json')+read('fine.json')+read('pieces.json')
for v in cases:
 ep=v['ep'];i=(int(v['task'])-1)//2
 a=dict(np.load(old/'matched'/(ep+'.npz')));s=dict(np.load(v['case']+'/'+ep+'.npz'))
 n=int(s['hz'])//5;b=s['sub'][:,8*i:8*i+8];both=(b[:,6].astype(int)&96)==96
 v["contact"]=first((b[:,6].astype(int)&96)>0,n*5)
 tcp=s['tcp'][1:];q=s['q'];dist=np.linalg.norm(tcp-b[n-1::n,:3],axis=1)*1000
 near=np.minimum.accumulate(dist)<50
 aligned=near&(dist<50)&(s['dist']<=22)&(s['span'][1:]>=.044)
 close=a['phase'][1:]==2
 at=int(np.argmax(close))
 first2=first(both,n*5)
 valid=a['ok'][1:]
 v.update(firstBoth=first2,aligned_s=first(aligned,5),during_ms=int((both&np.repeat(close,n)).sum())*200/n,
          closeBlocks=int(np.sum(close&(s['block']&1>0))),closeValid=int(sum(close&valid)),
          q_mae_deg=np.mean(abs(np.degrees(q[1:]-a['ref'][1:]))[valid],0).tolist(),
          limited_mm=np.mean(np.linalg.norm(np.array([c.tcp(x) for x in s['limited']])-a['xyz'][1:],axis=1)[valid])*1000,
          closeZ=float((b[at*n,2]-.022)*1000))
 # 只在已通过前序阶段后搜索后续事件，额外要求实际指面不超过原穿透阈值。
 eligible=np.repeat(np.r_[False,np.maximum.accumulate(aligned)[:-1]],n)&both
 stable=False;lift=False;held=0
 for l,h in intervals(eligible):
  if h-l<2*n:continue
  if q[max(0,l//n-5):l//n+2,5].max()-q[l//n+1:h//n+2,5].min()<np.radians(3):continue
  if (b[l:h,7]>.0005).any() or (s['sub'][l:h,26]>.0005).any():continue
  stable=True;held=max(held,h-l)
  for x,y in intervals(b[l:h,2]>=.042):
   if (y-x)*2<5*n:continue
   ix=np.arange((l+x)//n,(l+y)//n)
   if len(ix) and (tcp[ix,2]-s['tcp'][l//n,2]>=.015).all() and s['dist'][ix].max()<33:lift=True
 passed=[near.any(),aligned.any(),eligible.any(),stable,lift,*v['independent'][5:]]
 v['ordered']=np.logical_and.accumulate(passed).tolist()
 v['failure']=(['接近','对齐','双触','稳夹','抬升','搬运','释放','撤离','通过'])[sum(v['ordered'])]
dump('stages.json',cases)
for case in ['base','split','candidate']:
 vs=[v for v in cases if v['case']==case]
 print(case,np.sum([v['ordered'] for v in vs],0),sum(v['closeBlocks'] for v in vs),sum(v['during_ms']>0 for v in vs),sum(v['fixed'] is not None and (v['moving'] is None or v['fixed']<v['moving']) for v in vs),sum(v['moving'] is not None and (v['fixed'] is None or v['moving']<v['fixed']) for v in vs))
 print([(v['ep'],v['during_ms']) for v in vs if v['during_ms']])
