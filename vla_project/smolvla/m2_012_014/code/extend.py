from eval14 import *
v=read(U/'sim-progress.json' if (U/'sim-progress.json').exists() else U/'sim.json');rows=v['rows'];a=len(rows);assert 15<=a<=189
b=model();restore(b,v['step'])
l=g['tasks']['01']['language'];q=rows[-1]['pred'][1]
p=subprocess.Popen(['bash','native.sh','code/world.py','loop',str(a)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
try:
 for k in range(a,189):
  print(json.dumps(q),file=p.stdin,flush=True);z=json.loads(p.stdout.readline());assert z['i']==k
  image=np.asarray(Image.open(U/'visual'/f'sim{k:03}.png').convert('RGB'))
  y,t=infer(b,image,q,l,seed+k)
  rows.append(dict(q=q,tcp=z['tcp'],pred=y.tolist(),seed=seed+k,timing=t))
  q=y[1].tolist()
  if k%10==0:print(k,sum(t),np.round(q,3));put(U/'sim-progress.json',v)
finally:
 p.stdin.close();p.wait()
put(U/'sim-full.json',v)
