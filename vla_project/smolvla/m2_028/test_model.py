from source28 import *
import numpy as np,sys
if sys.argv[1]=='observed':
 from model28 import sim16,judge
 limits=bounds
else:
 import sim16
 from goal16 import judge
 limits=lim
assert np.array_equal(sim16.lim,limits)
q=np.asarray(rows('EP-000026')[0]['state']['q']).copy()
q[-1]=1.45
t=sim16.Bullet(q)
start=q.copy();steps=[]
for x in [1.5,1.580000211589793,profile['upper_rad'],profile['upper_rad']+.05,1.2]:
 y=q.copy();y[-1]=x
 before=q.copy();q,diag=t.move(q,y)
 assert max(abs(before-q))<=.2000000001
 assert abs(diag['requested'][-1]-np.clip(min(x,limits[-1][1]),before[-1]-.2,before[-1]+.2))<1e-8
 steps.append(dict(raw=y.tolist(),q=q.tolist(),tcp=sim16.c.tcp(q).tolist(),pos=diag['pos'],diagnostics=diag))
data=[dict(q=start.tolist(),pos=sim16.balls.tolist(),steps=steps)]
g=judge(data,'01')
assert g['raw_limit_count']==(1 if sys.argv[1]=='observed' else 3) and g['executed_limit_count']==0
result=dict(mode=sys.argv[1],steps=[dict(raw=v['raw'][-1],requested=v['diagnostics']['requested'][-1],executed=v['q'][-1],block=v['diagnostics']['block']) for v in steps],score=g)
print(result['steps'])
save(out/('simulation-'+sys.argv[1]+'.json'),result)
