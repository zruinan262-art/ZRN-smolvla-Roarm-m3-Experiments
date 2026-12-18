"""V1 抓取候选。只写离线验证记录，所有时长均为匀速假设，未标定为固件参数。"""
from path_trial import *
from scipy.spatial import ConvexHull
from gap import Surface
from itertools import product
R=18.
p,a,opposition=contact(R,113.)
offset=np.array([6.,0.,0.])
def build(target,goal,tilt=50.,roll=15.):
 # 夹爪先留横向间隙下降，再贴近固定指。放置时附加小幅滚转使重力方向离开固定指。
 tags=[];via=[]
 def add(tag,u):
  tags.append(tag);via.append(u)
 op=start.copy();op[5]=q[5]
 add('open',op)
 def hover(h,dx=offset,grip=q[5]):return pose(target+[0,0,h],90,local=p+dx,grip=grip)
 add('approach',hover(100))
 for h in range(95,-1,-5):add('descend',hover(h))
 for f in np.arange(5,-1,-1)/6:add('align',hover(0,offset*f))
 add('pinch',hover(0,offset*0,a))
 for h in range(5,131,5):add('lift',hover(h,offset*0,a))
 moves=[via[-1]]
 for t in np.linspace(0.,1.,31)[1:]:
  dest=(target+[0,0,130])*(1-t)+goal*t
  u=pose(dest,90+(tilt-90)*t,roll=np.deg2rad(roll*t),grip=a,local=p)
  add('carry',u);moves.append(u)
 u=via[-1].copy();u[5]=q[5];add('release',u)
 for v in moves[-2::-1]:
  u=v.copy();u[5]=q[5];add('withdraw',u)
 add('return',op);add('park',start)
 return tags,via
def margin_to_box(b,box):
 center=np.array(box['center_m'])*1000
 half=np.array(box['size_m'])*500
 return np.linalg.norm(np.maximum(np.abs(b-center)-half,0))-R
def localize(b,m):return (b-m[:3,3])@m[:3,:3]
def depths(b,mm):
 return np.array([fixed.nearest(localize(b,mm[5]))[0],moving.nearest(localize(b,mm[6]))[0]])-R
def rimcheck(goal):
 # 只看投影四边形的竖直落点余量，不假设框内宽度与外宽相等。
 guards=[]
 for camera in [x,x2]:
  poly=world(left,camera,60)[:,:2]
  guards.append(cv2.pointPolygonTest(poly.astype('float32'),tuple(goal[:2]),True)-R)
 return guards
def run(target,goal,name):
 tags,via=build(target,goal)
 path,samp,r=screen(tags,via)
 stages=r['stages']
 summary=dict(target_mm=target.tolist(),release_mm=goal.tolist(),start_model_rad=start.tolist(),contact_local_mm=p.tolist(),estimated_contact_open_rad=a,angle_between_contact_normals_deg=opposition,ideal_sphere_radius_mm=R,world_screen=r,geometry='discrete sampled; no dynamics; assumed contacts',actuator_commands=0,hardware_approved=False)
 cfg=json.loads(Path('scene.json').read_text())
 g=cfg['boxes']
 collisions=[];floor=[];ballenv=[];tcpdelta=[];arm=[];alignment=[];centers=[]
 # 球在两指接触后按刚性随动，只复核携球几何。离开后假设球留在白框底部。
 sides=[Surface(m) for m in mesh[:5]]
 lowids=[v[ConvexHull(v).vertices] for v in verts[1:]]
 mm=[fk(u) for u in path]
 for i,m in enumerate(mm):
  tcpdelta.append(np.linalg.norm(m[-1][:3,3]-1000*np.array(samp[i]['tcp_m'])))
  floor.append(min((v@matx[2,:3]+matx[2,3]).min() for v,matx in zip(lowids,m[1:7])))
  if i<=stages['pinch']['last']:b=target
  elif i<=stages['release']['last']:b=tf(p,m[5])
  else:b=np.r_[goal[:2],R]
  centers.append(b)
  if i<=stages['release']['last']:ballenv.append([margin_to_box(b,t) for t in g])
  if stages['approach']['first']<=i<=stages['pinch']['last'] or stages['release']['first']<=i<=stages['release']['last']:
   collisions.append([i,*depths(b,m)])
  if stages['descend']['first']<=i<=stages['descend']['last']:
   alignment.append(localize(b,m[5])[:2]-p[:2]-offset[:2])
  # 对非手指几何使用包围盒下界，近于球半径再找三角面。
  clearance=[]
  for k in range(5):
   ball=localize(b,m[k]);v=verts[k]
   lb=np.linalg.norm(np.maximum(0.,np.maximum(ball-v.max(0),v.min(0)-ball)))
   clearance.append(lb-R if lb>R else sides[k].nearest(ball)[0]-R)
  arm.append(min(clearance))
 assert max(tcpdelta)<1e-5
 contacts=np.array(collisions)
 def phase_gap(label):
  return contacts[(contacts[:,0]>=stages[label]['first'])&(contacts[:,0]<=stages[label]['last']),1:].min(0).tolist()
 # 释放初始、半开与全开三种状态下的重力投影。忽略空气、弹跳和球初速度。
 fall={}
 for i in [stages['release']['first'],(stages['release']['first']+stages['release']['last'])//2,stages['release']['last']]:
  z=np.arange(.25,goal[2]-R,.25)
  dif=np.array([depths(goal-[0.,0.,dz],mm[i]) for dz in z])
  fall[str(i)]=dif.min(axis=0).tolist()
 post=np.array(centers)[stages['release']['last']+1:]
 post_clear=[]
 for b,m in zip(post,mm[stages['release']['last']+1:]):
  for j in [5,6]:
   v=verts[j];pt=localize(b,m[j]);lb=np.linalg.norm(np.maximum(0,np.maximum(pt-v.max(0),v.min(0)-pt)))
   post_clear.append(lb-R if lb>R else depths(b,m)[j-5])
 summary.update(fk_max_difference_mm=max(tcpdelta),min_nonbase_table_mm=min(floor),ball_obstacle_min_mm={t['id']:float(k) for t,k in zip(g,np.min(ballenv,axis=0))},min_nonjaw_ball_lower_bound_mm=min(arm),descent_max_lateral_error_mm=float(np.linalg.norm(alignment,axis=1).max()),jaw_gap_mm={tag:phase_gap(tag) for tag in ['approach','descend','align','pinch','release']},held_gap_mm=(pair(p,a)-R).tolist(),drop_vertical_jaw_margin_mm=fall,basket_vertical_rim_margin_mm=rimcheck(goal),retreat_ball_gap_lower_bound_mm=min(post_clear))
 summary['geometric_pass']=bool(not r['reject'] and min(floor)>0 and min(arm)>0 and np.min(ballenv)>-1e-5 and min(post_clear)>0 and min(rimcheck(goal))>0 and contacts[:,1:].min()>-1e-5 and np.min(list(fall.values()))>-1e-5 and max(abs(pair(p,a)-R))<1e-5)
 # 仅保存模型采样点，不包含固件字段或者发送时刻。
 np.savez_compressed(name+'.npz',model_samples_rad=path,ball_assumed_mm=np.array(centers),tcp_mm=1000*np.array([s['tcp_m'] for s in samp]),moving_mesh_low_mm=floor)
 Path(name+'.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
 print(name,r['sample_count'],r['reject'],{k:v for k,v in summary.items() if k.endswith('_mm') and k!='start_model_rad'},summary['geometric_pass'],flush=True)
 return summary
if __name__=='__main__':
 add_baskets()
 run(center,basket,'candidate')
