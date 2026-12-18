"""只对归档姿态执行几何假设检查。输出无时间戳的模型关节采样，不能作为指令。"""
import sys,subprocess,hashlib,os
from collections import Counter
from pick import *
from geometry import x,x2,world,sphere
HERE=Path.cwd()
repo=Path.home()/'roarm_ws'
offline=repo/'vla_project/m3s/offline'
sys.path.insert(0,str(offline))
from audit_v1 import sample_path,geometry_summary,model_start
from guard import OfflineGuard
start=model_start(np.array(json.loads(Path('../M3S-002.1-RESTORE-001/J5-result.json').read_text())['end']),limits)
config=json.loads((offline/'workspace.json').read_text())
left=np.array([[693,458],[767,431],[862,548],[780,583]])
right=np.array([[854,685],[930,649],[1013,799],[940,847]])
def add_baskets():
 cfg=json.loads((offline/'workspace.json').read_text())
 for name,uv in [('white_left',left),('white_right',right)]:
  # 框用两组外参下的框顶包络和 140×100 近似外框的并集，再加 10 mm 假设余量。
  clouds=[]
  for cam in [x,x2]:
   p=world(uv,cam,60)
   z=p.mean(0)
   major=p[:2].mean(0)-p[2:].mean(0);major/=np.linalg.norm(major)
   minor=np.cross(major,[0,0,1])
   clouds.extend([z+i*70*major+j*50*minor for i in [-1,1] for j in [-1,1]])
   clouds.extend(p)
  lo=np.min(clouds,0)-10;hi=np.max(clouds,0)+10
  lo[2]=0;hi[2]=70
  cfg['boxes'].append(dict(id=name,center_m=((hi+lo)/2000).tolist(),size_m=((hi-lo)/1000).tolist()))
 cfg['assumptions']+=' Temporary screening: two filled basket envelopes to 70 mm; not surveyed.'
 Path('scene.json').write_text(json.dumps(cfg,indent=2))
 return cfg
def scene(points):
 # 复用原 C++ 检查器与原 SRDF，在额外的局部场景副本中加入两只白框。
 inp=''.join(' '.join(map(str,p))+'\n' for p in points)
 exe=Path('/tmp/m3s-offline-scene-build/scene_check')
 res=subprocess.run(['bash','-c','source /opt/ros/humble/setup.bash && exec "$@"','scene',str(exe),'roarm_m3.urdf','roarm_m3.srdf','scene.json','--audit-stdin'],input=inp,text=True,capture_output=True,check=True)
 samples=[]
 for line in res.stdout.splitlines():
  c=line.split('\t')
  if c[0]=='sample':
   assert int(c[1])==len(samples)
   samples.append(dict(in_bounds=c[2]=='1',scene=[],strict_self=[]))
  elif c[0]=='workspace':
   samples[-1].update(tcp_m=list(map(float,c[1:4])),highest_mesh_z_m=float(c[4]),tcp_inside=c[5]=='1',height_inside=c[6]=='1')
  elif c[0]=='contact':samples[-1][c[1]].append(sorted(c[2:]))
 assert len(samples)==len(points) and all('tcp_m' in s for s in samples)
 return samples
def route(ball=center,drop=basket,tilt=50):
 tags=[];via=[]
 def add(tag,u):
  tags.append(tag);via.append(u)
 op=start.copy();op[-1]=q[5];add('open',op)
 hover=ball+[0.,0.,100.]
 add('approach',pose(hover,90))
 for h in range(95,-1,-5):add('descend',pose(ball+[0,0,h],90))
 add('contact',pose(ball,90,grip=closed))
 for h in range(5,131,5):add('lift',pose(ball+[0,0,h],90,grip=closed))
 # 升起后逐步调整腕角；靠近远端白框时需要倾斜手腕。
 for t in np.linspace(0.,1.,31)[1:]:
  dest=(ball+[0,0,130])*(1-t)+drop*t
  add('transfer',pose(dest,90+(tilt-90)*t,grip=closed))
 add('release',pose(drop,tilt))
 for u in reversed([v for tag,v in zip(tags,via) if tag=='transfer'][:-1]):
  new=u.copy();new[5]=q[5];add('withdraw',new)
 add('withdraw',pose(ball+[0,0,130],90))
 add('return',op);add('park',start)
 return tags,via
def screen(tags,via):
 pts,spans=sample_path(start,via)
 samp=scene(pts)
 summary=geometry_summary(samp,spans)
 summary.pop('samples')
 bound=config['candidate_envelope']['offline_screen_speed_rad_s']
 reasons=Counter();stages={}
 for tag,(i,j) in zip(tags,spans):
  block=samp[i:j+1]
  ok=all(s['tcp_inside'] and s['height_inside'] and not s['scene'] and not s['strict_self'] and s['in_bounds'] for s in block)
  dt=max(.05,max(abs(pts[j]-pts[i]))/.08)
  guard=OfflineGuard(1.,limits[:,0],limits[:,1],[bound]*6)
  guard.observe(0.,0.,connected=True)
  r=guard.check_segment(pts[i],pts[j],dt,0.,connected=True,collision_free=ok)
  if r:reasons[(tag,r)]+=1
  stage=stages.setdefault(tag,dict(first=i,last=j,nominal_s=0,max_rate=0))
  stage['last']=j;stage['nominal_s']+=dt;stage['max_rate']=max(stage['max_rate'],max(abs(pts[j]-pts[i]))/dt)
 summary.update(reject={str(k):v for k,v in reasons.items()},stages=stages,ideal_duration_s=sum(s['nominal_s'] for s in stages.values()))
 return np.array(pts),samp,summary
if __name__=='__main__':
 cfg=add_baskets()
 print(cfg['boxes'][-2:],flush=True)
 tags,via=route()
 path,samp,r=screen(tags,via)
 print({k:v for k,v in r.items() if k not in ['segment_sample_index_ranges','stages']})
 print(r['stages'])
