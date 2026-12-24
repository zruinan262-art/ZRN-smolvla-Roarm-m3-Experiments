from geometry16 import *
from features import phase_record,stages
P=Path('predictions');reports=Path('reports')
def scores():
 s=read('selection.json')['best']
 a=np.load(P/f'E-{s}.npz');q=a['states'];y=a['target'];rows=lines('datasets/test/source.jsonl')
 z=[rows[i] for i in a['ids']];codes=np.array([v['task'] for v in z]);ph={ep:phase_record(ep)[1] for ep in set(v['episode'] for v in z)}
 masks=np.array([ph[v['episode']][v['slot']+1:v['slot']+6] for v in z])
 delta=lambda u:np.degrees(np.diff(np.concatenate([q[:,None],u],1),axis=1))
 move=abs(delta(y)).max(2)>.25
 out={};models=dict(hold=np.repeat(q[:,None],5,1),velocity=q[:,None]+a['velocity'][:,None]*np.arange(1,6)[None,:,None]);tim={}
 for k,f in [('base',U/'E-0.npz'),('first',U/'E-1000.npz'),('best',P/f'E-{s}.npz'),('second',Path('../M2-016/predictions/E-800.npz'))]:
  b=np.load(f);assert np.array_equal(a['ids' if f.parent!=U else 'original'],b['ids'])
  models[k]=b['pred'][:,:5];tim[k]=b['times']
 for k,p in models.items():
  e=np.degrees(p-y);d=delta(p);out[k]={}
  for t in ['全部']+sorted(set(codes)):
   pick=codes==t if t!='全部' else np.ones(len(codes),bool)
   def stats(mask):
    x=e[pick][mask[pick]];n=len(x)
    return dict(n=n,mae=float(abs(x).mean()),rmse=float(np.sqrt((x*x).mean())),joint_rmse=np.sqrt((x*x).mean(0)).tolist(),axis=abs(x).mean(0).tolist()) if n else None
   def event(sgn,stage):
    delays=[];count=0
    for i in np.where(pick)[0]:
     gt=np.where((sgn*delta(y)[i,:,5]>=3)&(masks[i]==stage))[0]
     if not len(gt):continue
     count+=1;hit=np.where(sgn*d[i,:,5]>=3)[0]
     if len(hit):delays.append(int(hit[0]-gt[0])*.2)
    return dict(windows=count,hits=len(delays),abs_s=float(np.mean(np.abs(delays))) if delays else None)
   out[k][t]=dict(windows=int(pick.sum()),all=stats(move|~move),moving=stats(move),still=stats(~move),stages={v:stats(masks==j) for j,v in enumerate(stages)},close=event(-1,2),release=event(1,6),mean_acc_deg_step2=float(abs(np.diff(d[pick],axis=1)).mean()),max_step_deg=float(abs(d[pick]).max()),limit_rate=float(((p[pick]<lim[:,0])|(p[pick]>lim[:,1])).any(2).mean()),seconds=tim[k][pick].mean(0).tolist() if k in tim else None)
 ref=np.load('../M2-016/predictions/E-800.npz')
 for key in ['target','states','ids','original','velocity']:assert np.array_equal(ref[key],a[key])
 dump(reports/'evaluation.json',out)
 np.savez(P/'common.npz',q=q,target=y,ids=a['ids'],task=codes,phases=masks,**models)
def languages():
 out={}
 for name,f in [('first',U/'language.json'),('second',Path('../M2-016/predictions/language.json')),('best',P/'language.json')]:
  out[name]={}
  for key,v in read(f).items():
   p=np.array(v['pred'])[:,:,:5];origin=c.tcp(v['q'])*1000
   xyz=np.array([c.tcp(q) for q in p.reshape(-1,6)]).reshape(3,6,5,3)*1000
   end=xyz[:,:,-1];yc=end[:,:,1].reshape(3,3,2)
   # E horizontal order +Y green, red, blue. Evaluate paired effects and absolute motion separately.
   gain=yc[:,:,0]-yc[:,:,1];tol=yc[:,1]-yc[:,0];rb=yc[:,0]-yc[:,2]
   alt={k:float(abs(np.degrees(np.array(v[k])-p[:,0])).mean()) for k in ['swap_image','swap_q'] if k in v}
   dirs=baskets[np.arange(6)%2] if key=='carry' else balls[np.arange(6)//2]
   out[name][key]=dict(seed=v['seeds'],slot=v['slot'],origin=origin.tolist(),paths=xyz.tolist(),closer=(np.linalg.norm(end-dirs*1000,axis=2)<np.linalg.norm(origin-dirs*1000,axis=1)).sum(0).tolist(),lang_sd_mm=xyz.std(1).mean(),seed_sd_mm=xyz.std(0).mean(),colors_ordered=int(((tol>0)&(rb>0)).sum()),left_above_right=int((gain>0).sum()),side_diff_mm=gain.tolist(),ablate_deg=alt)
 dump(reports/'language.json',out)
if __name__=='__main__':
 k=sys.argv[1];done=reports/(k+'.done')
 if not done.exists():
  globals()[k]()
  done.write_text(str(read('selection.json')['best']))
