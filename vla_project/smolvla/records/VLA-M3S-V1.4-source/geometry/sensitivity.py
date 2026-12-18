"""位置与尺寸敏感性。禁止把对准一个假设的路径用于另一组球位。"""
from validate import *
def margin(u,target,r):
 m=fk(u)
 return depths(target,m)+R-r
def evaluate(path,r,nominal,targets):
 info=json.loads(Path(nominal+'.json').read_text())
 phases=info['world_screen']['stages']
 pick=phases['pinch']['last']; desc=phases['descend']
 out={}
 for name,pt in targets.items():
  surface=np.r_[pt[:2],r]
  # 距离很大时可跳过悬停前的轨迹；近球区逐采样检查两只指尖。
  gaps=np.array([margin(u,surface,r) for u in path[desc['first']:pick+1]])
  app=gaps[:desc['last']-desc['first']+1].min(axis=0)
  final=gaps[-1]
  out[name]=dict(center_mm=surface.tolist(),vertical_approach_min_mm=app.tolist(),min_until_pinch_mm=gaps.min(0).tolist(),at_hypothetical_pinch_mm=final.tolist(),early_contact=bool(min(app)<-1e-5),dual_geometric_contact=bool(np.max(np.abs(final))<1e-5 and gaps.min()>-1e-5))
  print(nominal,r,name,app.round(2),final.round(2),flush=True)
 return out
if __name__=='__main__':
 targets={'mid':center,'A':sphere(x,[587,749],58),'B':sphere(x2,[587,749],58)}
 info={}
 for name,pt in targets.items():
  base='candidate' if name=='mid' else 'recentered-'+name
  if name!='mid':run(np.r_[pt[:2],R],basket,base)
  path=np.load(base+'.npz')['model_samples_rad']
  info[base]={str(r):evaluate(path,r,base,targets) for r in ([16,18,20] if name=='mid' else [18])}
 Path('sensitivity.json').write_text(json.dumps(info,indent=2))
