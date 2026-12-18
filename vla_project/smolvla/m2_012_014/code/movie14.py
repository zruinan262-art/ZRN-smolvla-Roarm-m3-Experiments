from world import *
from PIL import Image,ImageDraw,ImageFont
import subprocess
V=U/'video'
ep='EP-000038';r=lines(R/ep/'sync.jsonl')
lang=read(R/ep/'task.json')['language']
fontbytes=Path('/mnt/c/Windows/Fonts/msyh.ttc').read_bytes()
import io
@lru_cache(None)
def face(size):return ImageFont.truetype(io.BytesIO(fontbytes),size)
def text(x,y,s,size=22,color='#183549'):
 d.text((x,y),s,font=face(size),fill=color)
def movie(name,ids,render,speed=5):
 global frame,d
 p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-s','1280x720','-pix_fmt','rgb24','-r',str(speed),'-i','-','-vf','fps=30','-c:v','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(V/(name+'.mp4'))],stdin=subprocess.PIPE)
 try:
  for j,i in enumerate(ids):
   frame=Image.new('RGB',(1280,720),'#eff4f6');d=ImageDraw.Draw(frame)
   d.rectangle((0,0,1280,101),fill='#102e41')
   text(34,14,'M2-014    /    '+name[3:]+'    ·    '+lang,28,'white')
   text(34,58,'RoArm-M3-S    /    '+ep+'    /    5 Hz    ·    离线实验    ·    时隙 '+str(i),20,'#94ded6')
   render(i)
   d.rectangle((0,712,(j+1)*1280/len(ids),720),fill='#0a948c')
   if j==len(ids)//2:frame.save(U/'visual'/(name[:2]+'.jpg'),quality=91)
   p.stdin.write(frame.tobytes())
 finally:p.stdin.close()
 assert p.wait()==0
def stage(i):
 return '准备与接近' if i<260 else '抓取' if i<=279 else '抬升' if i<291 else '搬运' if i<310 else '释放' if i<320 else '撤离'
def actual(i):
 if r[i]['paired_index']==None:text(60,300,'缺少同步观测 · 此处留空',34);return
 with Image.open(R/ep/r[i]['camera']['image']) as im:
  frame.paste(im.resize((960,540),Image.LANCZOS),(20,132))
 text(1005,135,'人工辅助 · 实拍',26)
 text(1005,186,'估计阶段　'+stage(i),20)
 for k,a in enumerate(r[i]['state']['q']):text(1005,248+47*k,f'J{k+1}     {math.degrees(a):7.2f}°')
 text(1005,570,'关节为真实反馈',20,'#08796d')
 text(1005,612,'HUMAN_ASSISTED',18)
if __name__=='__main__' and 'real' in sys.argv:movie('01_实际人工示教',list(range(len(r))),actual)
def shots():
 n=read(U/'selection.json')['best']
 streams=[np.load(U/f'movie-{step}.npz') for step in [0,n]]
 assert np.array_equal(streams[0]['slots'],streams[1]['slots'])
 lookup={int(s):j for j,s in enumerate(streams[0]['slots'])}
 mat=[None]*len(r);track=[];paths=[[],[],[]];meta={};j=None
 for i,x in enumerate(r):
  if x['paired_index']==None:
   track.append(None);paths=[[],[],[]];j=None;continue
  q=x['state']['q']
  if j is None:
   pair=[q,None,None];anchor=i
  else:
   pair=[q]+[a['pred'][j,i-anchor-1] for a in streams]
  if i in lookup:nextj=lookup[i]
  else:nextj=None
  row=[]
  for k,y in enumerate(pair):
   if y is None:row.append(None);continue
   tcp=c.tcp(y);dist=np.linalg.norm(tcp-balls[0])
   paths[k].append(tcp)
   row.append(dict(q=y,xyz=tcp,d=dist,path=paths[k][-22:]))
  track.append(row);meta[i]=[anchor,i-anchor]
  if nextj is not None:
   j=nextj;anchor=i;paths[1:]=[[c.tcp(q)],[c.tcp(q)]]
 view=View(620)
 colors=['#08796d','#ac5121','#305dc4']
 titles=['人工反馈','原始模型  /  Step 0',f'微调模型  /  Step {n}']
 def render(v,i,k,w):
  im=view.frame14(v['q'],i)
  color=tuple(int(colors[k][s:s+2],16) for s in [5,3,1])
  cv2.polylines(im,[view.project(v['path'])],False,color,4,cv2.LINE_AA)
  cv2.circle(im,tuple(view.project(v['xyz'])),6,color,-1,cv2.LINE_AA)
  return Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB)).resize((w,w),Image.LANCZOS)
 def stats(v):
  return 'XYZ   '+'  '.join(str(round(x*1000)) for x in v['xyz'])+' mm',f'距红球 {v["d"]*1000:.0f} mm    开度 {math.degrees(v["q"][5]):.1f}°'
 def single(i,k):
  if not track[i] or not track[i][k]:text(52,300,'同步缺失或片段起点 · 无前序预测',30);return
  v=track[i][k];a,b=meta[i]
  frame.paste(render(v,i,k,566),(30,118))
  text(646,136,titles[k],32,colors[k]);text(646,198,'OFFLINE_TEACHER_FORCED_PREDICTION',19)
  text(646,238,f'实拍输入 #{a}    预测第 {b} 步    参考阶段 · '+stage(i),22)
  for j,s in enumerate(stats(v)):text(646,304+44*j,s,25)
  text(646,424,'J1–J6  /  °',20);text(646,462,'    '.join(f'{x:.1f}' for x in np.degrees(v['q'])),23)
  text(646,548,'每 10 步重新输入真实观测，缺失处重新分段。',20)
  text(646,590,'含非评分时段。球与框为静态估计位置。',20)
  text(646,632,'不计算接触或抓取成功率。',20)
 def trio(i):
  if not track[i]:text(60,300,'缺少同步观测 · 此处留空',30);return
  for k,v in enumerate(track[i]):
   x=23+419*k;text(x,111,titles[k],23,colors[k])
   if v is None:continue
   frame.paste(render(v,i,k,397),(x,152))
   for j,s in enumerate(stats(v)):text(x,557+j*33,s,20)
  a,b=meta[i]
  text(24,646,f'真实观测 #{a}    预测步 {b}/10    ·    参考阶段 {stage(i)}    ·    球框静态，含非评分时段，未模拟接触',20)
  text(24,678,'OFFLINE_TEACHER_FORCED_PREDICTION    /    每个动作块重新输入实拍图像和真实关节',17)
 out={}
 for k,label in enumerate(['human','base','tuned']):
  vals=[(float(v[k]['d']),i) for i,v in enumerate(track) if v and v[k]]
  out[label]=dict(min_m=min(vals)[0],slot=min(vals)[1],n=len(vals),near_50mm=sum(d<.05 for d,i in vals))
 dump(U/'distances.json',out)
 for k,label in [(1,'02_SmolVLA微调前预测'),(2,'03_SmolVLA微调后预测')]:
  if (V/(label+'.mp4')).exists() and 'resume' in sys.argv:continue
  movie(label,range(len(r)),lambda i:single(i,k))
 if 'lastonly' not in sys.argv:movie('04_训练前后及人工示教对比',range(len(r)),trio)
 while not (U/'sim-full.json').exists():time.sleep(5)
 sim=read(U/'sim-full.json');rr=sim['rows']
 for a,b in zip(rr,rr[1:]):assert a['pred'][1]==b['q']
 series=[rr[0]['q']]+[p for a in rr for p in a['pred'][:2]]
 tcp=np.array([c.tcp(q) for q in series])
 def closed(i):
  k=max(0,(i-1)//2);q=series[i]
  v=dict(q=q,xyz=tcp[i],d=np.linalg.norm(tcp[i]-balls[0]),path=tcp[max(0,i-20):i+1])
  frame.paste(render(v,i,2,568),(25,124))
  text(635,132,f'运动学图像反馈  /  Step {n}',28,colors[2])
  text(635,183,'模拟相机输入　·　第 '+str(k+1)+' 个动作块',20)
  frame.paste(Image.open(U/'visual'/f'sim{k:03}.png').resize((222,222)),(635,226))
  for j,s in enumerate(stats(v)):text(869,252+j*45,s,19)
  text(635,475,'每两步重绘场景，再依据模拟图像和关节推理。',21)
  text(635,524,'只有初态取自实测，后续状态来自模型预测。',21)
  text(635,573,'理想关节跟随，无接触动力学，球保持静止。',21)
  text(868,378,f'时间 {i/5:.1f} s   J6 {math.degrees(q[-1]):.1f}°',18)
  text(635,631,'未完成抓放。轨迹显示最近 4 秒，0.5 倍速。',21,'#ac5121')
 movie('05_模型自主仿真尝试',range(len(series)),closed,2.5)
if __name__=='__main__' and 'all' in sys.argv and ('lastonly' in sys.argv or not (U/'rendered.json').exists()):
 shots()
 dump(U/'rendered.json',dict(fps=30,videos=sorted(p.name for p in V.glob('*.mp4'))))
