"""碰撞几何单变量。分块包络整片三角形，跨界面重复收录，避免漏面。"""
import sim16
from diagnose import *
original=sim16.hulls()
def parts():
 out=original[:5]
 for k,axis,edges in [(5,2,[.072,.09,.105]),(6,0,[.02,.035,.05])]:
  tri=c.load_triangles(c.NODES[k])
  for lo,hi in zip([-1]+edges,edges+[1]):
   group=tri[(tri[:,:,axis].min(1)<hi)&(tri[:,:,axis].max(1)>=lo)]
   p=np.unique(group.reshape(-1,3),axis=0)
   out.append((k,np.ascontiguousarray(p[ConvexHull(p).vertices],np.float64)))
 return out
pieces=parts()
sim16.hulls=lambda:pieces
with Pool(3) as pool:dump('pieces.json',pool.map(simulate,[(x,'pieces') for x in pilot+['EP-000004']]))
