from predict16 import *
from goal16 import judge,root,write,update
budget=read('manifests/goal.json')
def simulate(b,t,r,variant,seed):
 d=root/f'{t}-{r:02}';d.mkdir(exist_ok=True);log=d/'steps.jsonl';lang=g['tasks'][t]['language']
 proc=subprocess.Popen(['bash',str(C/'native.sh'),str(C/'sim16.py'),'bullet',variant],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 try:
  v=json.loads(proc.stdout.readline());rows=lines(log) if log.exists() else []
  with log.open('a') as f:
   for k in range(76):
    x=np.frombuffer(base64.b64decode(v.pop('rgb')),np.uint8).reshape(256,256,3).copy()
    img=d/f'{k:03}.png';n=min(5,378-5*k)
    if k<len(rows):
     assert np.array_equal(np.asarray(Image.open(img)),x) and v['q']==rows[k]['q']
     y=rows[k]['pred']
    else:
     if time.time()>=budget['stop'] and rows:break
     Image.fromarray(x).save(img);y,dt=infer5(b,x,v['q'],lang,seed+k);y=y.tolist()
    print(json.dumps(y[:n]),file=proc.stdin,flush=True)
    after=json.loads(proc.stdout.readline());applied=after.pop('steps')
    if k>=len(rows):
     row=dict(**v,pred=y,timing=dt,seed=seed+k,steps=applied)
     f.write(json.dumps(row,allow_nan=False)+chr(10));f.flush();rows.append(row)
    v=after
    # Irrecoverable disqualifications for the strict challenge. Preserve first full rollouts.
    if any(max(h['diagnostics']['depth_mm']+[h['diagnostics']['environment_overlap_mm']])>.5 for h in applied):break
    if k>=1 and all(s['diagnostics']['block']!=0 for z in rows[-2:] for s in z['steps']):break
 finally:proc.stdin.close();proc.wait()
 return rows
def main(b):
 s=read('selection.json')['best']
 for t in tasks:
  rows=read(S/('bullet'+t+'.json'))['rows'];d=root/(t+'-01');d.mkdir(exist_ok=True)
  write(d/'score.json',dict(**judge(rows,t),attempt=1,variant='reference_limited',seed=7014,execute=5,checkpoint=s,language=g['tasks'][t]['language']))
 data=update();print('initial',time.time())
 if time.time()<budget['stop']:

  for r in range(2,6):
   variant=budget['starts'][r-2];seed=budget['seeds'][r-2]
   for t in tasks:
    if time.time()>=budget['stop']:break
    if t=='01' and r==5:continue  # one further red-left slot already spent on matched kinematics
    if data['tasks'][t]['passed'] or (root/f'{t}-{r:02}'/'score.json').exists():continue
    print('start',r,t,time.time())
    rows=simulate(b,t,r,variant,seed)
    v=dict(**judge(rows,t),attempt=r,variant=variant,seed=seed,execute=5,checkpoint=s,language=g['tasks'][t]['language'])
    write(root/f'{t}-{r:02}'/'score.json',v);data=update()
    print('end',r,t,v['steps'],v['reason'],v['issues'],time.time())
   if time.time()>=budget['stop'] or all(h['passed'] for h in data['tasks'].values()):break
 write(root/'closed.json',dict(end=time.time(),count=len(data['all']),success=sum(w['success'] for w in data['all']),time_limit=time.time()>=budget['stop']))
