"""M2-011 扩展。独立采集回调只接收已绑定的 MJPG 和关节反馈，无硬件控制接口。"""
from pathlib import Path
import time,hashlib,json,threading,shutil
import numpy as np,cv2
from multi_task import TASKS,SPLITS,extract
from sync_control import MS,PERIOD
from sim16 import lim
single='Pick up the red ball and put it into the basket.'
profile={k:dict(identity='SYNTHETIC/path-'+k,size=s,roi=[0,0,*s],fps=f) for k,s,f in [('front',[480,270],10),('wrist',[320,240],15)]}
def bind(cfg):
 identities=set()
 if set(cfg) not in ({'front'},{'front','wrist'}):raise ValueError('模式')
 for v in cfg.values():
  key=v['identity']
  if not isinstance(key,str) or not key.strip() or key.strip().isdigit() or key in identities:raise ValueError('需唯一设备路径或序列号')
  identities.add(key)
  x,y,w,h=v['roi'];W,H=v['size']
  if min(x,y)<0 or min(w,h,v['fps'])<=0 or x+w>W or y+h>H:raise ValueError('ROI/FPS')
def save(path,obj):
 with path.open('x') as f:json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=1)
def readlines(path):return [json.loads(x) for x in path.read_text().splitlines()]
def log(path,items):
 with path.open('x') as f:
  for row in items:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
class Take:
 def __init__(self,path,cfg,kind,start,code,layout):
  bind(cfg)
  self.path=path;self.cfg=cfg;self.start=start;self.done=False
  self.task=dict(code=code,language=single if code=='red' else TASKS[code]['language'],layout=layout,split=SPLITS[layout],source=kind,training_eligible=False)
  self.frames={k:[] for k in cfg};self.locks={k:threading.Lock() for k in cfg};self.states={}
  path.mkdir()
  for k in cfg:(path/k).mkdir()
  save(path/'task.json',dict(self.task,cameras=cfg,start_ns=start,clock='host monotonic ns'))
 def image(self,k,identity,seq,ns,jpg,source_ns=None):
  with self.locks[k]:
   s=self.cfg[k];buf=self.frames[k]
   if self.done or identity!=s['identity']:raise ValueError('绑定或录制状态')
   im=cv2.imdecode(np.frombuffer(jpg,np.uint8),1)
   if im is None or list(im.shape[1::-1])!=s['size']:raise ValueError('尺寸或格式')
   digest=hashlib.sha256(jpg).hexdigest();reason=''
   if buf:
    last=buf[-1]
    if ns<=last['camera_ns'] or seq<=last['seq'] or digest==last['sha256']:reason='重复或乱序'
   name=f'{k}/{len(buf):07}.jpg'
   with (self.path/name).open('xb') as f:f.write(jpg)
   buf.append(dict(seq=seq,camera_ns=ns,source_ns=source_ns,image=name,sha256=digest,reason=reason))
 def state(self,row,late=False):
  j=row['slot']
  if self.done or j in self.states or len(row['q'])!=6 or not np.isfinite(row['q']).all():raise ValueError('关节反馈')
  self.states[j]=dict(row,late=late)
 def summarize(self,count,finished=False):
  slots=[];stats={};buckets={}
  for k in self.frames:
   with self.locks[k]:buf=self.frames[k].copy()
   if finished:log(self.path/(k+'.jsonl'),buf)
   buckets[k]={}
   for f in buf:
    j=(f['camera_ns']-self.start+PERIOD//2)//PERIOD
    buckets[k].setdefault(j,[]).append(f)
   loss=sum(max(0,y['seq']-x['seq']-1) for x,y in zip(buf,buf[1:]))
   stats[k]=dict(fps=len(buf)*5/count if count else 0,missing=loss,loss=loss/max(1,len(buf)+loss),repeat=sum(bool(f['reason']) for f in buf))
   if self.cfg[k].get('subsampled'):stats[k].update(missing=None,loss=None)
  for j in range(count):
   t=self.start+PERIOD*j;r=self.states.get(j);why=[]
   if not r:why.append('串口缺失')
   elif r['late'] or abs(r['rx_ns']-t)>100*MS:why.append('调度超时')
   rx=r['rx_ns'] if r else t
   item=dict(slot=j,center_ns=t,state=r,tx_ns=r and r['tx_ns'],rx_ns=r and rx)
   times=[]
   for k in self.cfg:
    f=min(buckets[k].get(j,[]),key=lambda x:abs(x['camera_ns']-rx),default=None)
    item[k]=f
    if not f:why.append(k+'断流或缺帧')
    elif f['reason']:why.append(k+f['reason'])
    else:
     times.append(f['camera_ns'])
     if abs(times[-1]-rx)>100*MS:why.append(k+'关节偏差')
   delta=abs(times[0]-times[1])/MS if len(times)==2 else None
   if delta!=None and delta>50:why.append('双摄偏差')
   if delta is not None and item['front']['sha256']==item['wrist']['sha256']:why.append('相同视图')
   slots.append(dict(item,camera=item['front'],gap_ms=delta,ok=not why,reasons=why,paired_index=None if why else j))
  return slots,stats
 def stop(self,count,outcome):
  # 上游两路回调退出后封存。
  self.done=True
  slots,stats=self.summarize(count,True)
  log(self.path/'sync.jsonl',slots)
  result=dict(source=self.task['source'],outcome=outcome,count=count,valid=sum(x['ok'] for x in slots),streams=stats)
  if slots:result.update(extract(self.path,slots,self.task,lim))
  save(self.path/'outcome.json',result)
  return result
