from audit import *
from PIL import Image,ImageDraw
out={}
for n,e in enumerate(read('audit/inventory.json')['episodes']):
 name=e['ep'];meta=read('cache/'+name+'.json');rgb=np.load('cache/'+name+'.npy',mmap_mode='r')
 rows=lines(R/name/'sync.jsonl')
 values={r['slot']:[*r['state']['xyz_mm'],math.degrees(r['state']['q'][5])] for r in rows if r['paired_index']!=None}
 p=max(i for i,(x,y,z,j) in values.items() if x<305 and z<-92 and j>27)
 far=[i for i,(x,y,z,j) in values.items() if x>308 and z<120 and j>26 and i>p]
 end=far[-1]
 def change(i):return values[i][-1]-values.get(i-1,values[i])[-1]
 close=min([i for i in values if p-18<=i<=p and values[i][2]<-85 and values[i][-1]>27],key=change)
 release=max([i for i in far if i>=end-16],key=change)
 lift=min([i for i in values if p<i<=release and values[i][2]>-50] or [p+1])
 k=[min(values),close,lift,(lift+release)//2,release,max(values)]
 k=[min(values,key=lambda j:abs(j-i)) for i in k]
 cover=[sum(s<=i<s+10 for s in e['starts']) for i in k]
 out[name]=dict(slots=k,windows=cover,xyzj=[values[i] for i in k],p=p,end=end)
 if n%6==0:sheet=Image.new('RGB',(6*170,6*132))
 for c,i in enumerate(k):
  im=Image.fromarray(rgb[meta[str(i)][0]])
  im.save('visual/%s-%d.jpg'%(name,c),quality=94)
  sheet.paste(im.crop((62,76,232,206)),(170*c,132*(n%6)))
 ImageDraw.Draw(sheet).text((0,132*(n%6)),name[-2:]+' '+e['code'])
 if n%6==5:sheet.save('visual/g%d.jpg'%(n//6),quality=90)
dump('audit/stages.json',out)
