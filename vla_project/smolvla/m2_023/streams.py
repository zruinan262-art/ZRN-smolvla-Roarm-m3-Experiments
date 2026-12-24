"""复用 Sync.capture 的 preview(seq,False) 读帧约定。调用方传入已绑定源，无发现、打开、重连或控制逻辑。"""
from dual import *
def capture(rec,providers,feedback,stop):
 # feedback 仅消费既有状态流。相机、关节必须由同一 monotonic_ns 时钟打点。
 if set(providers)!=set(rec.cfg):raise ValueError('缺少源')
 errors=[]
 def camera(k):
  seq=-1
  try:
   while not stop.is_set():
    meta,jpg=providers[k](seq,False)
    if jpg is None:
     stop.wait(.003);continue
    rec.image(k,meta['identity'],meta['seq'],meta['camera_ns'],jpg,meta.get('source_ns'))
    seq=meta['seq']
  except Exception as error:
   errors.append((k,str(error)))
 workers=[threading.Thread(target=camera,args=(k,)) for k in providers]
 for worker in workers:worker.start()
 try:
  while not stop.is_set():
   row=feedback()
   if row is None:stop.wait(.003);continue
   slot=(row['rx_ns']-rec.start+PERIOD//2)//PERIOD
   if slot>=0:rec.state(dict(row,slot=slot),time.monotonic_ns()-row['rx_ns']>100*MS)
 finally:
  stop.set()
  for worker in workers:worker.join()
 log(rec.path/'stream_errors.jsonl',errors)
 return errors
