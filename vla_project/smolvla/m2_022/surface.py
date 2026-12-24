"""在子步末，复查 Bullet 双接触是否也靠近两片 STL 的真实三角面。"""
from diagnose import *
def dot(a,b):return (a*b).sum(-1)
def distance(t,p):
 # 距离到各三角面的最近点可能落在三条边上，或面内的正投影。
 a,b,d=t.astype(float).transpose(1,0,2)-p
 u=b-a;v=d-a;norm=np.cross(u,v);sq=dot(norm,norm)
 inside=(sq>1e-18)
 best=np.inf
 for x,y in [(a,b),(b,d),(d,a)]:
  e=y-x
  inside&=dot(np.cross(x,y).astype(float),norm)>=0
  r=x+e*np.clip(-dot(x,e)/np.maximum(dot(e,e),1e-25),0,1)[:,None]
  best=min(best,dot(r,r).min())
 return 1000*np.sqrt(min(best,(dot(norm[inside],a[inside])**2/sq[inside]).min(initial=np.inf)))-22
def test(v):
 ep=v['ep'];i=(int(v['task'])-1)//2;out=[]
 for case in ['base','candidate']:
  a=np.load(case+'/'+ep+'.npz');z=a['sub'];q=a['q'];b=z[23::24,8*i:8*i+8]
  for j in np.where((b[:,6].astype(int)&96)==96)[0]:
   m=matrices(q[j+1]);s=[]
   for l in [5,6]:
    p=m[l,:3,:3].T@(b[j,:3]-m[l,:3,3])
    s.append(distance(tris[l],p))
   out.append(dict(ep=ep,case=case,t=(j+1)/5,stl_mm=s,depth=b[j,7]*1000))
 return out
tris={l:c.load_triangles(c.NODES[l]) for l in [5,6]}
with Pool(4) as pool:dump('surface.json',sum(pool.map(test,rows),[]))
