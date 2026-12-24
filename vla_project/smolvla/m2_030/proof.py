from arm30 import *
from itertools import product
out=Z/'proof';out.mkdir(exist_ok=True)
def friction():
 rows=[]
 for p in sorted(runs.glob('*.json')):
  cfg=read(p)['cfg']
  if not cfg.get('motor'):continue
  with np.load(p.with_suffix('.npz')) as r:
   a=r['a'];o=a[:,6:63];v=r['drive'];n=cfg['name'];s=r['stage'];h=cfg['hz']
  tab=o[:,45]==256
  assert np.allclose(o[tab,56],.36,atol=1e-5)
  idx=(o[:,30]>.001)&(o[:,32]>.001)&(o[:,45]==0)&(o[:,2]>=.0425)
  hold=idx&(s=='HOLD')
  row=dict(name=n,ground=float(o[0,56]),max_motor_Nm=abs(v[:,5]).max(),mean_vertical_N=v[hold,20].mean() if hold.any() else None,weight_N=9.81*cfg['mass'])
  if idx.any():
   res=v[idx,18:]-np.diff(a[:,9:12],axis=0,prepend=a[:1,9:12])[idx]*cfg['mass']*h-[0,0,row['weight_N']]
   for side,k in [('fixed',30),('moving',32)]:
    u=o[idx,k+24-(k-30)//2]
    row[side+'_mu_min']=u.min();row[side+'_mu_max']=u.max()
    row[side+'_max_ratio']=np.max(o[idx,k+1]/o[idx,k])
   row['max_residual_N']=np.linalg.norm(res,axis=1).max()
  rows.append(row)
  if n in ('skin1','skin4','motor0','V16hybrid','V18hybrid'):
   with open(out/(n+'.csv'),'w') as fp:
    w=csv.writer(fp);w.writerow(['s','stage','X_mm','Y_mm','Z_mm','fixed_normal_N','fixed_shear_N','moving_normal_N','moving_shear_N','support_mask','fixed_mu','moving_mu','J6_Nm','net_finger_Z_N','J1_rad','J2_rad','J3_rad','J4_rad','J5_rad','J6_rad'])
    for j,x in enumerate(a):w.writerow([(j+1)/h,s[j],*(x[6:9]*1000),*x[36:40],x[51],*x[60:62],v[j,5],v[j,20],*x[:6]])
 with open(out/'balance.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def clearance():
 # 球心固定于目标局部坐标。将每个支撑平面向外偏置 R 得保守的无碰余量下界
 surfaces=[(k,p,.1) for k,p in hulls(0,True,True) if k>=5]
 for k,dim in [(5,[[-10.1,-9.8],[-13,13],[82,109]]),(6,[[28,57],[-6.3,-6],[-32,-6]])]:surfaces.append((k,np.array(list(product(*dim)))*.001,0))
 planes=[(k,ConvexHull(p*1000).equations,b) for k,p,b in surfaces]
 with open(out/'insertion.csv','w') as fp:
  w=csv.writer(fp);w.writerow(['J6_deg','fixed_clear_lower_mm','moving_clear_lower_mm','fixed_pad_plane_mm','moving_pad_plane_mm','axis_tip_chord_mm'])
  for d in [*range(0,98),97.822265625,math.degrees(1.24)]:
   m=matrices(ik(origin,np.deg2rad(d),x=12.9))
   x=(m[5]@np.array([12.9,0,104,1000]))
   c=[(m[k,:3,:3].T@(x[:3]-1000*m[k,:3,3])) for k in [5,6]]
   a=[np.max(e[:,:3]@c[k-5]+e[:,3])-b-22.5 for k,e,b in planes]
   w.writerow([d,min(a[0],a[1],a[4]),min(a[2],a[3],a[5]),a[4],a[5],np.linalg.norm(m[5,:3]@[-9.8,0,109,1000]-m[6,:3]@[57,-6.3,-19,1000])])
if __name__=='__main__':
 import math
 clearance();friction()
