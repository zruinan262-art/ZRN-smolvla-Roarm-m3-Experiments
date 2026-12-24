from robust import *
import base64,cv2,subprocess,sys
pickup="--pickup" in sys.argv
here=Path(__file__).resolve().parent
def setup():
 import world
 c.RADIUS=.0225
 world.balls[0]=best['pt']/1000;world.baskets[0]=box/1000
 v=sim16.view('bullet')
 v.mesh=np.ascontiguousarray(v.mesh[np.isin(v.mesh[:,-1],[0,1,2,3,4,5,6,7] if pickup else [0,1,2,3,4,5,6,7,10,11])])
 return v
def frame(s,i):
 rgb=v.frame(s.q,s.o[:3]-best['pt']/1000,i)
 im=np.zeros((256,256,3),np.uint8);im[26:230]=cv2.resize(rgb[32:288],(256,204),interpolation=cv2.INTER_AREA)
 return np.ascontiguousarray(im[:,:,::-1])
def predict(s,mid,i):
 im=frame(s,i)
 r=dict(image=base64.b64encode(im.tobytes()).decode(),q=s.q.tolist(),seed=7014+i,model=mid,language='Pick up the red ball.' if pickup else 'Put the red ball into the left basket.')
 prefix=Z/'policy'/f'{s.name}-{i:03d}'
 rec=prefix.with_suffix('.json')
 if rec.exists():
  old=read(rec)
  assert all(old[k]==r[k] for k in ('q','model','language','seed'))
  assert np.array_equal(cv2.imread(str(prefix)+'.png')[:,:,::-1],im)
  return np.array(old['action'])
 proc.stdin.write(json.dumps(r)+'\n');proc.stdin.flush()
 while True:
  l=proc.stdout.readline()
  if not l:raise RuntimeError('see model.log')
  if l.startswith('RESULT '):break
 y=json.loads(l[7:]);r.pop('image')
 p=Z/'policy'/f'{s.name}-{i:03d}'
 cv2.imwrite(str(p)+'.png',im[:,:,::-1]);save(str(p)+'.json',dict(r,**y))
 return np.array(y['action'])
def bridge(s):
 target=s.o[:3]*1000
 end=s.goal(target+[0,0,60],1.24)
 start=s.q.copy()
 n=int(s.hz*max(1.3,1.7*abs(end-start).max()))
 for k in range(n):
  t=(k+1)/n;s.step(start+(end-start)*t*t*(3-2*t),'ALIGN_ORACLE')
 s.pick(True)
def trial(mid,kind):
 name=f'V{mid}{kind}'
 if (runs/(name+'.json')).exists():return
 trialid='01-02' if pickup else '01-01'
 q=np.array(read('../M2-018/simulation/challenge/'+trialid+'/score.json')['initial']['q'])
 s=Sim(name,**dict(best,basket=not pickup),q=q,motor=True,mode=kind,seed=7014)
 dist=lambda:np.linalg.norm(c.tcp(s.q)-s.o[:3])*1000
 start=dist();s.cfg['start_dist']=start
 for i in range(36):
  actions=predict(s,mid,i)
  if i==0:
   check=cv2.imread(str(Z/'policy'/f'{s.name}-000.png'));assert np.count_nonzero((check[:,:,2]>140)&(check[:,:,0]<80))>30
  for raw in actions:
   prev=s.q.copy();end=prev+np.clip(np.clip(raw,lo,hi)-prev,-.2,.2)
   for j in range(1,49):
    t=j/48
    if kind=='smooth':t=t*t*(3-2*t)
    s.step(prev+t*(end-prev),'POLICY')
   if kind=='hybrid' and dist()<165 and start-dist()>30:break
  print(name,i,round(dist(),2),flush=True)
  if kind=='hybrid' and dist()<165 and start-dist()>30:
   s.cfg['handoff_distance']=dist();bridge(s);break
  if i>=4 and np.max(abs(np.array(s.log)[-720:,:6]-s.q))<.002:break
 s.finish()
if __name__=='__main__':
 v=setup()
 with subprocess.Popen(['bash',str(here/'policy.sh'),str(here/'infer30.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
  for mid in [16,18]:
   for k in (["pickup"] if pickup else ["hybrid","pure","smooth"]):trial(mid,k)
  proc.stdin.close()
