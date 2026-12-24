"""M2-029 实测续查。高度以实验桌面为唯一零点，所有覆盖仅作用于本进程。"""
from fk29 import *
import inspect,hashlib,subprocess
from pathlib import Path
root=Path('measured')
base=read('design.json')['scenes']
H0=(c.chain()[0][2][2,3]+c.chain()[2][2][2,3])*1000
assert abs(H0-123.059)<1e-6
rawh=sim16.hulls()
fixed=rawh[-2][1]*1000
mov=rawh[-1][1]*1000
z0,z1=fixed[:,2].min(),fixed[:,2].max()
pivot=c.chain()[6][2][:3,3]*1000
assert abs(pivot[2]-52.035)<1e-6
tests=['原始单球 c','基座承重面 +4','肩轴绝对高 134','可见长度 44 假设','转轴、指尖与 TCP 独立校核','关节与 FK 独立校核','球径 45、心高 22.5','肩轴 134 与球径 45']
def spec(n):
 assert n in range(8)
 return dict(name=tests[n],base=4 if n==1 else 0,H=134 if n in (2,7) else H0+(4 if n==1 else 0),radius=22.5 if n in (6,7) else 22,L=44 if n==3 else z1-z0)
def shape(n):
 # TEST-3 仅在独立副本按伸出轴投影缩放，横宽与厚度保持原网格。
 if n!=3:return rawh
 p=fixed.copy();p[:,2]=z0+(p[:,2]-z0)*44/(z1-z0)
 new=rawh.copy()
 new[-2]=(5,np.ascontiguousarray(p/1000))
 assert [k for k,h in new]==[k for k,h in rawh] and new[-1] is rawh[-1]
 assert np.max(np.abs(p-fixed))<.14 and abs(np.ptp(p[:,2])-44)<1e-8
 return new
def configure(n):
 x=spec(n);ch=c.chain();ch[0][2][2,3]=c.SUPPORT+x['base']/1000
 ch[2][2][2,3]=x['H']/1000-ch[0][2][2,3]
 if n not in (2,7):ch[2][2][2,3]=.051959
 assert abs(matrices(np.zeros(6))[2,2,3]*1000-x['H'])<1e-7
 return x
def writecsv(name,rows):
 with (root/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def rawcheck(d):
 ep=d['ep'];p=src.paths[ep];a=fk(d);rows=src.rows(ep)
 folder=p.parent.parent/read(p/'outcome.json')['connection']
 wire=(folder/'rx.bin').read_bytes()
 bytime={r['rx_ns']:r for r in read(folder/'session.json')['requests'] if r['valid']}
 for j,r in enumerate(rows):
  if not r['state']:
   assert not a['ok'][j] and j>0 and np.array_equal(a['ref'][j],a['ref'][j-1])
   continue
  t=r['rx_ns'];idx=bytime[t];x=idx['rx_offset']
  w=json.loads(wire[x:x+idx['rx_length']])
  q=[w[n] for n in 'bsetr']+[np.pi-w['g']]
  assert w['T']==1051 and np.array_equal(q,a['ref'][j]) and t==a['ns'][j] and a['ok'][j]
 return a
if __name__=='__main__':
 assert spec(7)['H']==134 and spec(1)['H']!=134
 save(root/'config.json',dict(source='用户现场直尺及照片估算，非卡尺标定',measured_mm=dict(shoulder=134,base_uncertain=4,diameter=45,ballTop=45,ringLift=0,length=44,thickness_envelope=20,width=40,pivotZ=64),tests=[spec(i) for i in range(8)],old=H0,table_mm=0,xy='M2-029 训练组估计，仅用于条件重放',scenes=base,urdf=str(c.URDF)))
 # 只增加观察通道，不改变碰撞判定或回退。主请求与备用请求共用最小间距。
 text=Path('cache/single.cpp').read_text()
 assert text.count('V u=m*p;')==1
 text=text.replace('V u=m*p;', '''V u=m*p;
   if(u.x()>=-.045 && u.x()<=.52 && u.y()>=-.42 && u.y()<=.38 && u.z()<o[42]) {o[42]=u.z();o[43]=id;}''').replace('if(k==8){o[27]', 'if(k==8){o[44]=max(o[44],double(depth));o[27]')
 for radius in [22,22.5]:
  f=root/'cache'/('r'+str(radius))
  cpp=Path(str(f)+'.cpp');cpp.write_text(text.replace('btSphereShape(.022)',f'btSphereShape({radius/1000})'))
  subprocess.run(['g++','-O2','-fPIC','-shared','-std=c++17','-I/usr/include/bullet',str(cpp),'-o',str(f)+'.so','-lBulletDynamics','-lBulletCollision','-lLinearMath'],check=True)
 for d in meta:print(d['ep'],rawcheck(d)['ok'].sum(),flush=True)
