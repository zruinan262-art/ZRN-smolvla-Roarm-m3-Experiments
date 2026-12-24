from fk29 import *
import score28,goal16,inspect,sys
# 不改正式判据。单框只平移目标框中心，评分仍使用相同内缩、速度、接触与否决项。
def adapted(judge):
 s=inspect.getsource(judge).replace('np.array([[.384,.092],[.374,-.072]])[(int(task)-1)%2]','targetbox')
 assert 'box=targetbox' in s
 env={'np':np,'bounds':src.bounds,'targetbox':layout['box'][:2]/1000}
 exec(s,env);return env['judge']
train=[d for d in meta if d['split']=='train']
def anchor(d,i):return fk(d)['mid'][key(d)[i],:2]
layout={k:np.r_[np.median([anchor(d,1) for d in train if d['layout'][:2]==k],axis=0),22.] for k in ['左侧','中央','右侧']}
layout['box']=np.r_[np.median([anchor(d,2) for d in train],axis=0),0.]
# 保留历史正式环境 A/B/C，同时在重建场景 a/b/c 上做控制变量比较。
options={'A':'历史三球两框 E','B':'A + 022 平面保护与独立 J6','C':'B + 028 开度上限','a':'单球单框 + 原控制','b':'a + 022','c':'b + 028','D':'c + 示例肩高 126.06','P':'c + 分片凸包','T':'c + 平滑插值'}
options.update(Jplus='c + J2 零点 +1°',Jminus='c + J2 零点 −1°',Xplus='c + 球 X 加 10 mm',Xminus='c + 球 X 减 10 mm')
orig2=c.chain()[2][2].copy()
def run(job):
 d,v=job;ep=d['ep'];a=fk(d);r=a['ref'];ok=a['ok']
 root=Path('single-'+v if v.islower() else v);root.mkdir(exist_ok=True);out=root/ep
 single=v not in 'ABC';new=v not in 'ABab';sep=v not in 'Aa'
 libfile=Path('cache/single.so' if single else 'cache/contact16.so').resolve()
 lib=ct.CDLL(str(libfile));lib.plane(int(sep));lib.config22.argtypes=[ct.c_double]*4;lib.config22.restype=None;lib.config22(.025,.6,120,30)
 shoulder=c.chain()[2][2];shoulder[:]=orig2
 if v in ['Jplus','Jminus']:
  theta=np.radians(1 if v=='Jplus' else -1)
  shoulder[:3,:2]=orig2[:3,:2]@np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
 shoulder[2,3]=.05496 if v=='D' else .051959
 sim16.hulls=(lambda:chunk) if v=='P' else initial_hulls
 if single:
  balls[0]=layout[d['layout'][:2]]/1000;baskets[0]=layout['box']/1000
  if v in ['Xplus','Xminus']:balls[0,0]+=.01 if v=='Xplus' else -.01
 else:balls[:]=baseballs;baskets[:]=baseboxes
 rules=np.array(src.bounds if new else src.lim)
 scorer=score28.judge if new else goal16.judge
 if single:scorer=adapted(scorer)
 q=np.clip(r[0],*rules.T)
 # 使用与历史相同的 Bullet 构造函数，单物体场景只换建场库。
 code=inspect.getsource(sim16.Bullet).replace("Path('cache/contact16.so').resolve()","libfile")
 env=dict(vars(sim16),libfile=libfile);exec(code,env)
 engine=env['Bullet'](q)
 actual,steps,z=execute(r,q,engine,sep,rules,case='ease' if v=='T' else 'base')
 if single:
  # 三球兼容数组的后两项没有物体。仅最近颜色诊断需要排除未使用列。
  assert not z[:,8:24].any()
 res=scorer([dict(q=q,pos=balls,steps=steps)],'01')
 if single:res['nearest_color']='红'
 i,k,l,h=key(d);close=np.arange(1,len(r));close=(close>i)&(close<=k)
 bl=np.array([s['diagnostics']['block'] for s in steps])
 bits=z[:,6].astype(int);both=(bits&96)==96
 data=z[23::24,:3];pos=np.vstack([balls[0],data])*1000
 tcp=np.array([c.tcp(x) for x in actual])*1000
 mid,span=map(np.array,zip(*map(jaw,actual)));mid*=1000
 feet=np.array([lowpos(matrices(x)) for x in actual])
 err=np.linalg.norm(tcp-a['tcp'],axis=1)
 j6=np.abs(np.degrees(actual[:,5]-r[:,5]))
 dist=np.linalg.norm(mid-pos,axis=1);near=np.linalg.norm(tcp-pos,axis=1)<50
 align=near&(dist<=22)&(span>=.044)
 stable=lift=False
 for L,H in intervals(both):
  if H-L<48 or not align[:L//24+1].any():continue
  if actual[max(0,L//24-5):L//24+2,5].max()-actual[L//24+1:H//24+2,5].min()<np.radians(3):continue
  if z[L:H,[7,26]].max()>.0005:continue
  stable=True
  for x,y in intervals(z[L:H,2]>=.042):
   ix=np.arange((L+x)//24+1,(L+y)//24+1)
   if y-x>=60 and len(ix) and (tcp[ix,2]-tcp[L//24,2]>=15).all() and dist[ix].max()<=33:lift=True
 during=both&np.repeat(close,24)
 def longest(mask):return max([b-a for a,b in intervals(mask)]+[0])*1000/120
 res.update(ep=ep,config=v,split=d['split'],layout=d['layout'][:2],firstAny=first(bits,120),firstFinger=first(bits&96,120),firstBoth=first(both,120),bothClose_ms=during.sum()*1000/120,longest_ms=longest(both),closeLongest_ms=longest(during),steady=stable,validLift=lift,aligned=align.any(),closeTable=int(((bl&1)>0)[close].sum()),closeSteps=close.sum(),tableMax_mm=z[:,28].max()*1000,tableAccepted_mm=max(0.,-feet[:,:,2].min()),tcp_mm=err[ok].mean(),tcpControl_mm=np.linalg.norm(tcp[ok]-a['tcp'][ok]-[0,0,3.001 if v=='D' else 0],axis=1).mean(),J6_deg=j6[ok].mean(),J6close_deg=j6[1:][close&ok[1:]].mean(),peak_N=z[:,30:34].max(0),rise_mm=z[:,2].max()*1000-22,move_mm=np.linalg.norm(z[:,:3]-balls[0],axis=1).max()*1000,final_mm=pos[-1],mid_mm=dist[k],close_tcp_mm=err[k],firstTable_s=first(bl&1,5),closeForce_N=z[np.repeat(close,24),30:34].max(0))
 np.savez_compressed(out,q=actual,limited=[s['diagnostics']['requested'] for s in steps],tcp=tcp,mid=mid,feet=feet,pos=pos,block=bl,sub=z)
 save(out.with_suffix('.json'),res)
 print(v,ep,res['reason'],res['blocks'],round(res['longest_ms']),flush=True)
initial_hulls=sim16.hulls;baseballs=balls.copy();baseboxes=baskets.copy();chunk=parts()
if __name__=='__main__':
 save('design.json',dict(scenes=layout,configs=options,status='HYPOTHETICAL / UNVERIFIED',fitted=[d['ep'] for d in train]))
 jobs=[(d,v) for v in sys.argv[1:] for d in meta if (v in ['A','B','C','a','b','c','D'] or d['split']=='train') and not (Path('single-'+v if v.islower() else v)/(d['ep']+'.json')).exists()]
 with Pool(6) as pool:pool.map(run,jobs,chunksize=1)
