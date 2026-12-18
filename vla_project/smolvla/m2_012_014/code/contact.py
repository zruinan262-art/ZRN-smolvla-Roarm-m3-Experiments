from world import *
def geometry(series):
 links=['link5','gripper_link']
 vertices={k:np.unique(c.load_triangles(k).reshape(-1,3),axis=0) for k in links}
 data=[]
 for i,q in enumerate(series):
  m=c.fk(q);tcp=c.tcp(q)
  v=dict(step=i,t=i/5,j6=float(np.degrees(q[5])),tcp_mm=(1000*tcp).tolist(),center_distance_mm=float(np.linalg.norm(tcp-balls[0])*1000))
  for key in links:
   pts=vertices[key]@m[key][:3,:3].T+m[key][:3,3]
   v[key]=dict(z_min_mm=float(pts[:,2].min()*1000),min_vertex_distance_mm=float(np.linalg.norm(pts-balls[0],axis=1).min()*1000))
  data.append(v)
 dump(U/'geometry.json',data)
 def first(f):return next((r['step'] for r in data if f(r)),None)
 closest=min(data,key=lambda v:v['center_distance_mm'])
 return dict(closest=closest,table=first(lambda v:any(v[k]['z_min_mm']<0 for k in links)),sphere=first(lambda v:any(v[k]['min_vertex_distance_mm']<22 for k in links)),below_steps=sum(any(v[k]['z_min_mm']<0 for k in links) for v in data),min_z_mm=min(v[k]['z_min_mm'] for v in data for k in links),sphere_steps=sum(any(v[k]['min_vertex_distance_mm']<22 for k in links) for v in data))
