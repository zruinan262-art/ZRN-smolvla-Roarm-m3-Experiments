from diagnose import *
from collections import Counter
def length(x):return np.linalg.norm(x,axis=-1)*1000
# 沿 link5 的 X 方向与两指三角面求交，取近端内表面；空截面不外推。
def section(tris,z):
 a,b,d=(tris+[0,.012,0]).transpose(1,0,2);u=b-a;v=d-a
 det=u[:,1]*v[:,2]-u[:,2]*v[:,1]
 keep=np.abs(det)>1e-14
 a,u,v,det=[x[keep] for x in [a,u,v,det]]
 s=(-a[:,1]*v[:,2]-(z-a[:,2])*v[:,1])/det
 t=(u[:,1]*(z-a[:,2])+u[:,2]*a[:,1])/det
 return (a[:,0]+u[:,0]*s+v[:,0]*t)[(s>=0)&(t>=0)&(s+t<=1)]
def width(deg):
 m=matrices(np.radians([0]*5+[deg]));r=np.linalg.inv(m[5])@m[6]
 tri=c.load_triangles('gripper_link')@r[:3,:3].T+r[:3,3]
 w=[]
 for z in [.08,.09,.10,.11]:
  x=section(c.load_triangles('link5'),z);y=section(tri,z)
  w.append(1000*(y.min()-x.max()) if x.size*y.size else None)
 return [deg,*w]
def geom(v):
 a=dict(np.load(old/'matched'/(v['ep']+'.npz')));i=(int(v['task'])-1)//2
 p=a['pos'][0,i];r=a['ref'];k=np.where((a['phase']==2)&a['ok'])[0][-1]
 ok=a['ok'];m=matrices(r[k]);lo=np.array([bottom(matrices(q)) for q in r])*1000
 f,g=m[5,:3]@[-.01078,-.00051,.118,1],m[6,:3]@[.065,-.0052,-.019,1]
 mid=(f+g)/2;d=a['xyz'][k]
 # 真实缺槽不计入几何指标
 np.savez_compressed('fk/'+v['ep'],low=lo,ok=ok,slot=a['slot'],q=r,tcp=a['xyz'],target=p)
 return dict(ep=v['ep'],slot=int(a['slot'][k]),j6=np.degrees(r[k,-1]),low=lo[ok].min(),atClose=lo[k].min(),tcp=(d-p).tolist(),center=(mid-p).tolist(),off=length(mid-d),gap=width(np.degrees(r[k,-1])),minTCP=length(a['xyz'][ok]-p).min(),minCenter=min(length(jaw(q)[0]-p) for q in r[ok]),fixedAtClose=length(f-p),movingAtClose=length(g-p),below=int((lo[ok].min(1)<0).sum()))
def models():
 data=[]
 inputs={x['name']:x for x in read(old/'inputs.json') if x['kind'] in ('approach','carry')}
 for v in lines(old/'inference.jsonl'):
  if v['image'] not in inputs:continue
  u=inputs[v['image']];ep=u['ep'];t=next(r['task'] for r in rows if r['ep']==ep)
  if v['prompt']!=t:continue
  a=np.load(old/'matched'/(ep+'.npz'));j=int(np.where(a['slot']==u['slot'])[0][0])
  if not a['ok'][j:j+6].all() or j+6>len(a['ok']):continue
  assert np.allclose(u['q'],a['ref'][j])
  pred=np.array(v['y'][:5]);truth=a['ref'][j+1:j+6]
  data.append(dict(model=v['model'],ep=ep,seed=v['seed'],phase=u['kind'],mae=np.abs(np.degrees(pred-truth)).mean(),j6=np.abs(np.degrees(pred[:,5]-truth[:,5])).mean(),end=length(c.tcp(pred[-1])-c.tcp(truth[-1]))))
 dump('prediction.json',data)
 closed=[]
 for t in range(1,7):
  for model in (16,18):
   key=f'{model}_{t:02d}-01';a=np.load(old/'closed'/(key+'.npz'));x=np.array([c.tcp(u) for u in a['raw']])
   expert=np.load(old/f'matched/EP-{37+t:06d}.npz');demo=expert['xyz'][expert['ok']]
   closed.append(dict(id=key,q0=a['q'][0].tolist(),execution=length(x-a['x'][1:]).mean(),expert_min=length(a['x'][1:26,None]-demo).min(1).mean(),steps=len(x)))
 dump('closed.json',closed)
for link in c.TREE.findall('link'):
 if link.find('visual') is None:continue
 for name in ['origin','geometry/mesh']:assert link.find('visual/'+name).attrib==link.find('collision/'+name).attrib
Path('fk').mkdir(exist_ok=True)
with Pool(4) as pool:dump('geometry.json',pool.map(geom,rows))
dump('width.json',[width(x) for x in range(0,86,5)])
models()
