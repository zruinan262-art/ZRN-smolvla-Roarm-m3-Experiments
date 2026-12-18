from page16 import *
from goal16 import root

def replay(t,v):
 r=v['attempt'];src=S/('bullet'+t) if r==1 else root/f'{t}-{r:02}'
 rows=read(S/('bullet'+t+'.json'))['rows'] if r==1 else lines(src/'steps.jsonl')
 a=[rows[0]]+[z for w in rows for z in w['steps']];m=(int(t)-1)//2
 tcp=np.array([x['tcp'] for x in a]);pos=np.array([x['pos'] for x in a]);q=np.array([x['q'] for x in a])
 return dict(q=q,tcp=tcp,pos=pos,dist=np.linalg.norm(tcp-pos[:,m],axis=1)*1000,src=str(src),last=len(rows)-1,frames=len(a),span=[jaw(x)[1]*1000 for x in q])
if __name__=='__main__':
 goal=read(root/'progress.json');traces={};paths={}
 for t,h in goal['tasks'].items():
  v=h['best'];a=traces[t]=replay(t,v)
  paths[t]=dict(src=a['src'],last=a['last'],frames=[p(x,int(t)-1,y) for x,y in zip(a['q'],a['pos'])])
 Path('challenge.js').write_text('const challenge='+json.dumps(dict(**goal,traces=paths),ensure_ascii=False,allow_nan=False,separators=(',',':'))+';')
