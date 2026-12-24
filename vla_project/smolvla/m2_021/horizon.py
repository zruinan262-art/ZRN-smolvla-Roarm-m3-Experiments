"""不拼接重叠窗口。按预测步长量化端点漂移，比较五步内与换块时的反向。"""
from sim16 import *
a=np.load('../M2-018/predictions/common.npz')
def fk_all(q):return np.array([c.tcp(x) for x in q.reshape(-1,6)]).reshape(-1,5,3)*1000
out={};target=fk_all(a['target'])
for k in ['second','best','hold']:
 err=np.linalg.norm(fk_all(a[k])-target,axis=2)
 out[k]=dict(tcp=err.mean(0).tolist(),axis=np.degrees(abs(a[k]-a['target'])).mean(0).tolist())
print([(k,np.round(v['tcp'],2)) for k,v in out.items()])
for m in [16,18]:
 sums=np.zeros((2,2))
 for v in read(f'fail{m}.json'):
  a=np.load('closed/'+v['id']+'.npz')
  d=np.diff(np.degrees(a['q']),axis=0)
  rev=((d[1:]*d[:-1]<0)&(np.minimum(abs(d[1:]),abs(d[:-1]))>=1)).any(1)
  cross=np.arange(1,len(d))%5==0
  for j,mask in enumerate([~cross,cross]):sums[j]+=[rev[mask].sum(),mask.sum()]
 print(m,sums,sums[:,0]/sums[:,1]);out[str(m)]=sums.tolist()
dump('horizon.json',out)
